"""Waits for "Hey Jarvis", "Jarvis" or "Jarvis, take rest". Windows' own speech recognizer does this on this computer: until it hears those words nothing is sent anywhere,
and nothing is kept at any time. It knows only the words below, and cannot write down what is being said."""
import base64, os, subprocess, threading, time

SURE = {"hey jarvis": 0.29, "jarvis": 0.45, "jarvis take rest": 0.3}  # a wrong rest costs one "Jarvis", a missed one leaves the microphone open  # how sure it must be, from 0 to 1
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
  static SpeechRecognitionEngine Make(string sounds){
    var e=new SpeechRecognitionEngine(new CultureInfo("en-US"));
    e.UpdateRecognizerSetting("CFGConfidenceRejectionThreshold",20);
    e.LoadGrammar(new Grammar(new MemoryStream(Encoding.UTF8.GetBytes(sounds))));
    e.EndSilenceTimeout=TimeSpan.FromMilliseconds(200); e.EndSilenceTimeoutAmbiguous=TimeSpan.FromMilliseconds(250); return e; }
  public static void Files(string sounds,string list){
    foreach(var f in list.Split('|')) using(var e=Make(sounds)){
      e.SetInputToWaveFile(f); var done=new ManualResetEvent(false); var o=new StringBuilder(Path.GetFileNameWithoutExtension(f));
      e.SpeechRecognized+=(s,a)=>o.Append("|"+a.Result.Text+"~"+a.Result.Confidence.ToString("0.00",CultureInfo.InvariantCulture)+"~"+a.Result.Audio.AudioPosition.TotalSeconds.ToString("0.0",CultureInfo.InvariantCulture));
      e.RecognizeCompleted+=(s,a)=>done.Set(); e.RecognizeAsync(RecognizeMode.Multiple); done.WaitOne(100000); Say(o.ToString()); } }
  public static void Live(string sounds,string awake){
    using(var e=Make(sounds)){
      var low=e.Grammars[0]; var up=new Grammar(new MemoryStream(Encoding.UTF8.GetBytes(awake))); up.Enabled=false; e.LoadGrammar(up);
      try{ e.SetInputToDefaultAudioDevice(); }catch(Exception){ Say("nomic"); return; }
      var heard=DateTime.UtcNow;
      e.AudioLevelUpdated+=(s,a)=>{ if(a.AudioLevel>0) heard=DateTime.UtcNow; };
      e.SpeechRecognized+=(s,a)=>Say(a.Result.Text+"~"+a.Result.Confidence.ToString("0.00",CultureInfo.InvariantCulture));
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
def is_call(line):
    words, _, sure = line.strip().partition("~")
    return words in SURE and float(sure.split("~")[0]) >= SURE[words]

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
                    elif "~" in line and self.is_on and is_call(line): self.called(line.startswith("jarvis take rest"))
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
