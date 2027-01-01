"""Waits for "Hey Jarvis", "Jarvis" or "Jarvis, take rest". Windows' own speech recognizer does this on this computer: until it hears those words nothing is sent anywhere,
and nothing is kept at any time. It knows only the words below, and cannot write down what is being said."""
import base64, os, re, subprocess, threading, time

# How sure it must be, from 0 to 1. A wrong rest costs one "Jarvis", a missed one leaves the microphone open.
SURE = {"hey jarvis": 0.6, "jarvis": 0.9, "jarvis take rest": 0.3}
ALIKE = {"hey jarvis": 0.2, "jarvis": 0.3}  # how much of the second look must sound like the name
QUIET = {"hey jarvis": 0.3, "jarvis": 0.8}  # seconds of quiet before a call: in the middle of talk or a film, what sounds like the name is not a call
def said(words, sounds): return "<one-of>" + "".join(f'<item><token sapi:pron="{s}">{words}</token></item>' for s in sounds.split(", ")) + "</one-of>"
# How it is called in Indian, British and American voices.
HEY, NAME = "h ey, h eh, h ay, ey, ow k ey, h eh l ow", "jh aa r b ax z, jh aa v ih s, jh aa r w ih s, jh aa r w ih z, jh aa r b ih z, jh ao b ih z, jh aa r v ih z, jh ao v ih z, jh aa w iy s, jh aa r b ih s, jh aa r v ih s, jh aa r v ax s, jh ao v ax s, jh aa v ih z, jh ao b ih s, jh aa r v ax z, z aa v ih z, jh aa r w iy z, jh ah v ih s, z aa r v ih z, jh ao v ih s"
# What only sounds like it. Without these the nearest thing it knows is the name.
REST = "t ey k r eh s t, t ey k r eh s, t ey k ax r eh s t, t eh k r eh s t, d ey k r eh s t, t ey k r ih s t"  # "take rest"
NOTREST = "t ey k n ow t s, t ey k ax n ow t, t eh s t, t ey k ax m eh s ih jh, t ey k ih t, t eh l m iy, r ay t, t ey k ax p ih k ch er, ow p ax n, r eh d, r iy d ih t, s eh n d, s t aa p, w ah t s, s eh t, t er n, s w ih ch t ax"
NOT = "k ah s t ax m er s er v ih s, m er s er v ih s, s er v ih s ih z, s er v ih ng, jh aa b, t r ae v ih s, d ey v ih s, s er v ih s, s er v ax s, n er v ax s, jh aa r, jh aa r z, ch aa r jh ih z, ch aa r jh, jh aa b ih z, h aa r v ax s t, g aa r b ih jh, d r ay v er z, jh ah s t, jh ah s t ih s, jh ah s t ih z, jh ah jh ih z, p er p ax s, m aa r v ax l, aa r t ih s t, jh ey m z, jh aa n, jh aa n z, y uw z ih z, ch oy s, v oy s ih z, ax d v ay s, k ah v er z, s er f ih s, p r ax v ay d z, d aa r k n ax s, g uw g ax l, s ih r iy, ax l eh k s ax, n ow v ax, h aa r d ax s t, p aa r t s, jh er n iy, jh ae z, jh ae k ih t s, ch ae n ax l z"
def grammar(*lines): return ('<?xml version="1.0"?><grammar version="1.0" xml:lang="en-US" root="r" xmlns="http://www.w3.org/2001/06/grammar" xmlns:sapi="http://schemas.microsoft.com/Speech/2002/06/SRGSExtensions" sapi:alphabet="x-microsoft-sapi">'
          '<rule id="r" scope="public"><one-of>' + "".join(f"<item>{x}</item>" for x in lines) + "</one-of></rule></grammar>")
CALL = (said("hey", HEY) + said("jarvis", NAME), said("jarvis", NAME), said("hey", HEY) + said("other", NOT), said("other", NOT))
SOUNDS = grammar(*CALL)  # while it rests
AWAKE = grammar(*CALL, said("jarvis", NAME) + said("take rest", REST), said("jarvis", NAME) + said("other", NOTREST))  # while it is awake: "take rest" too
LISTEN = r"""
$ErrorActionPreference='Stop'
Add-Type -ReferencedAssemblies System.Speech -TypeDefinition @'
using System; using System.Globalization; using System.IO; using System.Speech.Recognition; using System.Text; using System.Threading;
public class Wake {
  static void Say(string s){ lock(typeof(Wake)){ Console.Out.WriteLine(s); Console.Out.Flush(); } }
  static string N(double x){ return x.ToString("0.00",CultureInfo.InvariantCulture); }
  // How long it was quiet before these words began: since the end of whatever was heard last, understood or not.
  static double end=-9; static double Before(RecognitionResult r){ if(r==null||r.Audio==null) return 9; double from=r.Audio.AudioPosition.TotalSeconds,q=from-end; end=from+r.Audio.Duration.TotalSeconds; return Math.Max(0,Math.Min(9,q)); }
  // A second look at the same sound, as free speech: what else could have been said?
  static SpeechRecognitionEngine D; static void Ready(){ D=new SpeechRecognitionEngine(new CultureInfo("en-US")); D.LoadGrammar(new DictationGrammar()); }
  static string Second(RecognitionResult r){ if(r.Text.Contains("other")||r.Text.Contains("rest")) return ""; try{ if(D==null) Ready(); var m=new MemoryStream(); r.Audio.WriteToWaveStream(m); D.SetInputToWaveStream(new MemoryStream(m.ToArray())); var x=D.Recognize(TimeSpan.FromSeconds(3)); if(x==null) return "";
    var o=new StringBuilder(); foreach(var q in x.Alternates) o.Append(q.Text.Replace("|"," ").Replace("~"," ").Replace(";"," ")+";"); return o.ToString(); }catch(Exception){ return "?"; } }
  static string Tell(RecognitionResult r){ return r.Text+"~"+N(r.Confidence)+"~"+N(Before(r))+"~"+Second(r); }
  static SpeechRecognitionEngine Make(string sounds){
    var e=new SpeechRecognitionEngine(new CultureInfo("en-US"));
    e.UpdateRecognizerSetting("CFGConfidenceRejectionThreshold",20);
    e.LoadGrammar(new Grammar(new MemoryStream(Encoding.UTF8.GetBytes(sounds))));
    end=-9; e.SpeechRecognitionRejected+=(s,a)=>Before(a.Result);
    e.EndSilenceTimeout=TimeSpan.FromMilliseconds(200); e.EndSilenceTimeoutAmbiguous=TimeSpan.FromMilliseconds(250); return e; }
  public static void Files(string sounds,string list){
    foreach(var f in list.Split('|')) using(var e=Make(sounds)){ 
      e.SetInputToWaveFile(f); var done=new ManualResetEvent(false); var o=new StringBuilder(Path.GetFileNameWithoutExtension(f));
      e.SpeechRecognized+=(s,a)=>o.Append("|"+Tell(a.Result));
      e.RecognizeCompleted+=(s,a)=>done.Set(); e.RecognizeAsync(RecognizeMode.Multiple); done.WaitOne(100000); Say(o.ToString()); } }
  public static void Live(string sounds,string awake){
    using(var e=Make(sounds)){
      var low=e.Grammars[0]; var up=new Grammar(new MemoryStream(Encoding.UTF8.GetBytes(awake))); up.Enabled=false; e.LoadGrammar(up);
      try{ e.SetInputToDefaultAudioDevice(); }catch(Exception){ Say("nomic"); return; }
      try{ Ready(); }catch(Exception){}
      var heard=DateTime.UtcNow;
      e.AudioLevelUpdated+=(s,a)=>{ if(a.AudioLevel>0) heard=DateTime.UtcNow; };
      e.SpeechRecognized+=(s,a)=>Say(Tell(a.Result));
      e.RecognizeCompleted+=(s,a)=>Environment.Exit(0);
      e.RecognizeAsync(RecognizeMode.Multiple); Say("ready");
      // A microphone that was changed or unplugged goes silent for good: end, and be started again on the new one.
      new Thread(()=>{ while(true){ Thread.Sleep(5000); if((DateTime.UtcNow-heard).TotalMinutes>5) Environment.Exit(0); } }){IsBackground=true}.Start();
      string l; while((l=Console.In.ReadLine())!=null){ up.Enabled=l=="awake"; low.Enabled=!up.Enabled; } Environment.Exit(0); } }
}
'@
$sounds=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadLine())); $awake=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadLine())); $list=[Console]::In.ReadLine()
if($list){ [Wake]::Files($sounds,$list) } else { [Wake]::Live($sounds,$awake) }
"""
def start(files=(), sounds=SOUNDS):
    p = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", LISTEN], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf8", creationflags=0x08000000)
    p.stdin.write(base64.b64encode(sounds.encode()).decode() + "\n" + base64.b64encode(AWAKE.encode()).decode() + "\n" + "|".join(files) + "\n"); p.stdin.flush(); return p
def bones(t):
    """The consonants of a phrase, with those that sound alike written alike."""
    t = re.sub(r"dg|ch|sh|tj|g(?=[eiy])", "j", re.sub(r"[^a-z ]", "", t.lower()))
    t = re.sub(r"c(?=[eiy])|[szx]", "S", re.sub(r"ph|[vfwbp]", "B", t)).replace("j", "J")
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouhy ]", "", t))
def alike(guesses, words):
    """How much the guesses of the second look sound like the name: J, then perhaps B, then S. "Job is" and "john this" do, "customer" does not."""
    start, all_ = "^.{0,%d}J" % (5 if words[0] == "h" else 2), [bones(g) for g in guesses.split(";") if g.strip()]
    return sum(1 if re.search(start + "[rln]?B.{0,2}S", b) else 0.6 if re.search(start + ".{0,2}S", b) else 0 for b in all_) / max(1, len(all_))
def is_call(line, is_up=False):
    """All three must agree: it is sure enough, it was quiet before, and a second look at the same sound finds something like the name too. While it is awake it may be interrupted, so there quiet is not asked for."""
    words, sure, quiet, guesses = (line.strip().split("~") + ["", "", ""])[:4]
    if words not in SURE or float(sure or 0) < SURE[words]: return False
    return words not in ALIKE or (is_up or float(quiet or 9) >= QUIET[words]) and (guesses == "?" and float(sure) > 0.9 or alike(guesses, words) >= ALIKE[words])

def is_sure(line):
    """A call so clear that the microphone stays open until it is told to rest; and a "take rest" that needs nobody else to have heard it."""
    words, sure, quiet, guesses = (line.strip().split("~") + ["", "", ""])[:4]; sure = float(sure or 0)
    if words == "jarvis take rest": return sure >= 0.8
    return sure >= (0.75 if words == "hey jarvis" else 0.92) and alike(guesses, words) >= 0.5

class Wake:
    """Calls back when it is called, until it is closed."""
    def __init__(self, called):
        self.called, self.p, self.is_on, self.is_ready, self.is_up = called, None, True, False, False
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        while self.is_on:
            try:
                self.p = p = start()
                if not self.is_on: p.kill()
                for line in p.stdout:
                    if line.strip() == "ready": self.is_ready = True; self.awake(self.is_up)
                    elif "~" in line and self.is_on and is_call(line, self.is_up): self.called(line.startswith("jarvis take rest"), is_sure(line))
            except (OSError, ValueError): pass
            self.is_ready = False
            for _ in range(20):
                if self.is_on: time.sleep(0.5)
    def awake(self, is_up):
        """While it is awake, "Jarvis, take rest" is listened for as well."""
        self.is_up = is_up
        try: self.p.stdin.write("awake\n" if is_up else "rest\n"); self.p.stdin.flush()
        except (AttributeError, OSError, ValueError): pass
    def close(self):
        self.is_on = False
        if self.p and self.p.poll() is None: self.p.kill()
