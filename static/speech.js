// Browser/device speech synthesis API. Fallback always preserves visible text.
(function(){
  const btn=document.getElementById('speak'); const notice=document.getElementById('speechNotice');
  if(!btn)return;
  if(!('speechSynthesis' in window)){
    btn.disabled=true; notice.textContent='Audio playback is not supported on this device. Read the written guide.'; return;
  }
  btn.addEventListener('click',()=>{
    const text=document.getElementById('guideText')?.textContent?.trim()||'';
    if(!text){notice.textContent='No approved guide to read.';return;}
    window.speechSynthesis.cancel();
    try{const voice=new SpeechSynthesisUtterance(text);voice.lang='en-PH';voice.rate=0.9;
      voice.onerror=()=>{notice.textContent='Audio is unavailable. The written guide remains available.';};
      window.speechSynthesis.speak(voice);notice.textContent='Reading approved text aloud.';
    }catch(e){notice.textContent='Audio is unavailable. Please read the written guide.';}
  });
})();
