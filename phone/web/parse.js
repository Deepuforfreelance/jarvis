/* One thing only: words that mean somebody may be in danger. Then the page shows a helpline (shell.js, HELP: change it for your country) as well. */
window.Parse = { crisis:t => /\b(kill(?:ing)? my ?self|suicid\w*|want to die|wanna die|end (?:it all|my life)|no reason to live|hurt(?:ing)? my ?self|self.?harm)\b/i.test(t || '') };
