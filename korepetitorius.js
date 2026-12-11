/* Brėžly 2.0 - AI korepetitorius, vienintelis programos rodinys (be pamokų). Mokymosi ciklas: tema -> AI paaiškina ir
   duoda mažą užduotį -> studentas nubraižo -> „Nubraižiau – patikrink“ (ar Ctrl+Alt+T AutoCAD'e) -> AI patikrina pagal brėžinį.
   Naudoja brezly.js pagalbines: $, esc, api, sg, nustatytiRodini, pranesti, INFO, miniIjungtas, miniPiesti.
   Serverio pusė - korepetitorius.py, destytojo_akis.py, brezinio_santrauka.py, ai_tiekejai.py. */
const Kor={
  nust:null, zinutes:[], laukia:false, priedas:null, kont:null, akis:null, tikrina:false,
  rezimas:null,
  REZIMAI:[["mokytis","Mokytis","Veda užuominomis - supranti pats"],
           ["pagalba","Greita pagalba","Trumpai: komanda ir kur spausti"],
           ["atsiskaitymas","Atsiskaitymas","Patikra prieš pateikiant darbą"]],
  PATIKRINK:"Nubraižiau – patikrink.",
  GREITI:[["Paaiškink paprasčiau","Paaiškink paprasčiau."],["Kita užduotis","Duok kitą užduotį."]],
  MAKS_FAILAS:10*1024*1024,

  async rodyti(){
    nustatytiRodini("korepetitorius"); $("#vPam").textContent="Korepetitorius";
    this.rezimas=this.rezimas||sg("kor_rezimas")||"mokytis";
    $("#vidus").innerHTML=`<div class="kor">
      <div class="kor-galva">
        <div><h1 class="ant1">Korepetitorius</h1><p class="po1">Mokykis AutoCAD su AI: paaiškins, duos užduotį ir patikrins, ką nubraižei.</p></div>
        <div class="kor-galvos-mygt"><button class="btn" id="korNaujas" onclick="Kor.isvalyti()" hidden>Naujas pokalbis</button>
          <button class="btn kor-nust-btn" onclick="Kor.nustatymuLangas()" title="AI nustatymai">AI nustatymai</button></div>
      </div>
      <div class="skirt kor-rez" role="tablist" aria-label="Režimas">${this.REZIMAI.map(([id,p,a])=>
        `<button role="tab" aria-selected="${this.rezimas===id}" class="${this.rezimas===id?"akt":""}" onclick="Kor.keistiRezima('${id}')" title="${esc(a)}">${esc(p)}</button>`).join("")}</div>
      <div class="kor-tinklas">
        <section class="kor-pokalbis" aria-label="Pokalbis"><div id="korTurinys"></div></section>
        <section class="kor-sonas" aria-label="Tavo brėžinys"><div id="korSonas"></div></section>
      </div></div>`;
    this.piestiSona();
    if(!this.nust){ $("#korTurinys").innerHTML=`<p class="kor-tylu">Kraunama...</p>`;
      try{ this.nust=await api("/api/kor_nustatymai",{}); }catch(e){ this.nust=null; } }
    if(rodinys!=="korepetitorius") return;
    this.piestiTurini();
  },
  turiRakta(){ return !!(this.nust&&this.nust.turi_rakta); },
  tiekejoVardas(){ const t=(this.nust?.tiekejai||[]).find(x=>x.id===this.nust?.tiekejas); return t?t.pavadinimas:"AI"; },

  keistiRezima(id){
    this.rezimas=id; sg("kor_rezimas",id);
    document.querySelectorAll(".kor-rez button").forEach((b,i)=>{ const ak=this.REZIMAI[i][0]===id; b.classList.toggle("akt",ak); b.setAttribute("aria-selected",ak); });
    this.piestiZinutes();
    api("/api/kor_nustatymai",{rezimas:id}).catch(()=>{});
  },

  /* ---------- pokalbio sritis ---------- */
  piestiTurini(){
    const t=$("#korTurinys"); if(!t) return;
    if(!this.turiRakta()){ t.innerHTML=this.vedlys(); return; }
    t.innerHTML=`<div class="kor-zinutes" id="korZinutes" aria-live="polite"></div>
      <div class="kor-ivestis">
        <div class="kor-priedas" id="korPriedas" hidden></div>
        <div class="kor-eil">
          <label class="btn kor-prisegti" title="Pridėti užduotį (PDF arba nuotrauką)">Užduotis
            <input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,application/pdf,image/png,image/jpeg,image/webp" onchange="Kor.prisegti(this)" hidden></label>
          <textarea id="korIvestis" rows="1" placeholder="Rašyk klausimą" aria-label="Klausimas korepetitoriui"
            onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();Kor.siusti();}" oninput="Kor.aukstis(this)"></textarea>
          <button class="btn pagr" id="korSiusti" onclick="Kor.siusti()">Siųsti</button>
        </div>
        <small class="kor-pastaba">Atsako ${esc(this.tiekejoVardas())}. Brėžly AI siunčia tik tavo klausimą, brėžinio santrauką ir pridėtą failą.</small>
      </div>`;
    this.piestiZinutes(); this.piestiPrieda();
    setTimeout(()=>$("#korIvestis")?.focus(),50);
  },
  aukstis(el){ el.style.height="auto"; el.style.height=Math.min(el.scrollHeight,160)+"px"; },

  piestiZinutes(){
    const z=$("#korZinutes"); if(!z) return;
    const naujas=$("#korNaujas"); if(naujas) naujas.hidden=!this.zinutes.length||this.laukia;
    if(!this.zinutes.length&&!this.laukia){
      const temos=(this.nust&&this.nust.temos)||[];
      z.innerHTML=`<div class="kor-tuscia">
        <h2>Ką nori išmokti?</h2>
        <p class="kor-tylu">Pasirink temą: paaiškinsiu esmę, duosiu mažą užduotį AutoCAD'e ir patikrinsiu, ką nubraižei.</p>
        <ol class="kor-temos" aria-label="Temos eilės tvarka">${temos.map(t=>`<li><button class="kor-tema" onclick="Kor.tema('${esc(t.id)}')">${esc(t.pavadinimas)}</button></li>`).join("")}</ol>
        <div class="kor-pradzios">
          <button class="kor-pr" onclick="Kor.tema('nulis')"><b>Mokytis nuo nulio</b><span>Niekada nebraižei AutoCAD'e - pradėsim nuo pirmo failo</span></button>
          <button class="kor-pr" onclick="document.querySelector('.kor-prisegti input').click()"><b>Įkelk užduotį</b><span>PDF ar nuotrauka - gausi planą žingsniais</span></button>
          <button class="kor-pr" onclick="Kor.patikrinti(true)"><b>Patikrink mano brėžinį</b><span>Dėstytojo akimis, prieš atsiskaitymą</span></button>
        </div></div>`;
      return;
    }
    z.innerHTML=this.zinutes.map(m=>m.role==="user"
      ? `<div class="kor-z kor-man"><div class="kor-burb">${m.priedas?`<span class="kor-failas">${esc(m.priedas)}</span>`:""}${m.tekstas?`<span>${esc(m.tekstas)}</span>`:""}</div></div>`
      : m.klaida
        ? `<div class="kor-z kor-ai"><div class="kor-burb kor-klaida"><b>Nepavyko</b><span>${esc(m.klaida)}</span>
            ${m.kodas==="raktas"||m.kodas==="limitas"||m.kodas==="modelis"?`<button class="btn" onclick="Kor.nustatymuLangas()">AI nustatymai</button>`:`<button class="btn" onclick="Kor.kartoti()">Bandyti dar kartą</button>`}</div></div>`
        : `<div class="kor-z kor-ai"><div class="kor-burb" translate="no">${this.md(m.tekstas)}</div></div>`).join("")
      + (this.laukia?`<div class="kor-z kor-ai"><div class="kor-burb kor-galvoja" role="status"><i></i><i></i><i></i><span>Galvoju...</span></div></div>`:"")
      + this.greitiHtml();
    z.scrollTop=z.scrollHeight;
  },
  /* Po AI atsakymo „Mokytis“ režime - mokymosi ciklo mygtukai */
  greitiHtml(){
    const pask=this.zinutes[this.zinutes.length-1];
    if(this.laukia||!pask||pask.role!=="assistant"||pask.klaida||this.rezimas!=="mokytis") return "";
    return `<div class="kor-greiti"><button class="btn pagr" onclick="Kor.nubraiziau()" title="Arba Ctrl+Alt+T AutoCAD'e">Nubraižiau – patikrink</button>
      ${this.GREITI.map(([p,t],i)=>`<button class="btn" onclick="Kor.siusti(I18N.vertimas(Kor.GREITI[${i}][1]))">${esc(p)}</button>`).join("")}</div>`;
  },
  paskutinisAtsakymas(n){
    const m=[...this.zinutes].reverse().find(x=>x.role==="assistant"&&!x.klaida); if(!m) return "";
    const t=String(m.tekstas).replace(/\*\*|`/g,"").replace(/\s+/g," ").trim();
    return n&&t.length>n?t.slice(0,n-1)+"…":t;
  },
  async tema(id){
    if(!this.turiRakta()){ if(rodinys!=="korepetitorius") await this.rodyti(); pranesti("Pirma prijunk nemokamą AI."); return; }
    this.keistiRezima("mokytis");
    const t=((this.nust&&this.nust.temos)||[]).find(x=>x.id===id);
    this.siusti(id==="nulis"||!t?I18N.vertimas("Noriu išmokti AutoCAD nuo nulio."):I18N.vertimas(`Išmokyk mane: ${t.pavadinimas}.`));
  },
  /* „Nubraižiau – patikrink“: mygtukas, mini kortelė ir Ctrl+Alt+T AutoCAD'e */
  async nubraiziau(){
    if(rodinys!=="korepetitorius"&&!miniIjungtas()) await this.rodyti();
    if(!this.nust){ try{ this.nust=await api("/api/kor_nustatymai",{}); }catch(e){} }
    if(!this.turiRakta()){ if(rodinys!=="korepetitorius") await this.rodyti(); pranesti("Pirma prijunk nemokamą AI."); return; }
    if(this.laukia) return;
    this.siusti(I18N.vertimas(this.PATIKRINK));
  },
  /* Saugus mažas markdown: tik **paryškinimas**, `kodas`, sąrašai ir pastraipos */
  md(t){
    const eil=esc(t).split(/\n/); let html="", sar=null;
    const vidus=s=>s.replace(/\*\*(.+?)\*\*/g,"<b>$1</b>").replace(/`([^`]+)`/g,"<code>$1</code>");
    for(const e of eil){
      const n=e.match(/^\s*(\d+)[.)]\s+(.*)$/), b=e.match(/^\s*[-*•]\s+(.*)$/);
      if(n||b){ const tipas=n?"ol":"ul"; if(sar!==tipas){ if(sar) html+=`</${sar}>`; html+=`<${tipas}>`; sar=tipas; } html+=`<li>${vidus((n?n[2]:b[1]))}</li>`; continue; }
      if(sar){ html+=`</${sar}>`; sar=null; }
      if(e.trim()) html+=`<p>${vidus(e.replace(/^#+\s*/,""))}</p>`;
    }
    return html+(sar?`</${sar}>`:"");
  },

  prisegti(input){
    const f=input.files&&input.files[0]; input.value=""; if(!f) return;
    const ext=(f.name.split(".").pop()||"").toLowerCase();
    const tipas=f.type||({pdf:"application/pdf",png:"image/png",jpg:"image/jpeg",jpeg:"image/jpeg",webp:"image/webp"}[ext]||"");
    if(!["application/pdf","image/png","image/jpeg","image/webp"].includes(tipas)){ pranesti("Galima įkelti PDF, PNG, JPG arba WEBP."); return; }
    if(f.size>this.MAKS_FAILAS){ pranesti("Failas per didelis (daugiausia 10 MB)."); return; }
    if(tipas==="application/pdf"&&this.nust&&!(this.nust.tiekejai||[]).find(x=>x.id===this.nust.tiekejas)?.pdf){
      pranesti(`${this.tiekejoVardas()} neskaito PDF - įkelk nuotrauką arba Nustatymuose pasirink Gemini.`); return; }
    const r=new FileReader();
    r.onload=()=>{ this.priedas={vardas:f.name,tipas,duomenys:String(r.result)}; this.piestiPrieda(); $("#korIvestis")?.focus(); };
    r.readAsDataURL(f);
  },
  piestiPrieda(){
    const p=$("#korPriedas"); if(!p) return;
    p.hidden=!this.priedas;
    p.innerHTML=this.priedas?`<span class="kor-failas">${esc(this.priedas.vardas)}</span><button class="kor-x" onclick="Kor.priedas=null;Kor.piestiPrieda()" aria-label="Pašalinti failą">✕</button>`:"";
  },

  async kontekstas(){
    try{ this.kont=await api("/api/kor_kontekstas",{kalba:INFO.kalba}); }catch(e){ this.kont=null; }
    this.piestiSona(); return this.kont;
  },
  async siusti(tekstas){
    if(this.laukia) return;
    const ivestis=$("#korIvestis");
    tekstas=String(tekstas??(ivestis?ivestis.value:"")).trim();
    const priedas=this.priedas;
    if(!tekstas&&!priedas) return;
    if(ivestis){ ivestis.value=""; this.aukstis(ivestis); }
    this.zinutes.push({role:"user",tekstas,priedas:priedas&&priedas.vardas});
    this.priedas=null; this.piestiPrieda(); this.laukia=true; this.paskutinis={tekstas,priedas}; this.piestiZinutes(); this.mygtukas();
    if(miniIjungtas()) miniPiesti();
    const k=await this.kontekstas();
    const kontekstas=k&&k.santrauka?{santrauka:k.santrauka,pastabos:k.pastabos}:{santrauka:null};
    let r;
    try{ r=await api("/api/kor_klausti",{tekstas,rezimas:this.rezimas,kontekstas,priedas,kalba:INFO.kalba}); }
    catch(e){ r={ok:false,kodas:"tinklas",klaida:"Ryšio su Brėžly klaida. Pabandyk dar kartą."}; }
    this.laukia=false;
    this.zinutes.push(r.ok?{role:"assistant",tekstas:r.atsakymas}:{role:"assistant",klaida:r.klaida||"Nepavyko gauti atsakymo.",kodas:r.kodas});
    if(rodinys==="korepetitorius"){ this.piestiZinutes(); this.mygtukas(); }
    if(miniIjungtas()) miniPiesti();
  },
  kartoti(){
    const p=this.paskutinis; if(!p) return;
    this.zinutes=this.zinutes.slice(0,-2); this.priedas=p.priedas||null; this.siusti(p.tekstas);
  },
  mygtukas(){ const b=$("#korSiusti"); if(b){ b.disabled=this.laukia; b.textContent=this.laukia?"Galvoju...":"Siųsti"; } },
  async isvalyti(){ this.zinutes=[]; this.priedas=null; await api("/api/kor_isvalyti",{}).catch(()=>{}); this.piestiZinutes(); this.piestiPrieda(); },

  /* ---------- šoninė: brėžinys ir „Dėstytojo akis“ ---------- */
  piestiSona(){
    const s=$("#korSonas"); if(!s) return;
    const k=this.kont, sa=k&&k.santrauka;
    const busena=!k?"Dar netikrinta":!k.prisijungta?"AutoCAD neprijungtas":!sa?"Brėžinys neatidarytas":sa.failas;
    const lapai=sa?(sa.lapai||[]).filter(l=>(l.turinys??l.objektai)>0).map(l=>l.vardas):[];
    s.innerHTML=`<h2 class="kor-s-ant">Tavo brėžinys</h2>
      <p class="kor-busena ${sa?"yra":""}" ${sa?'translate="no"':""}>${esc(busena)}</p>
      ${sa?`<p class="kor-s-info">${sa.model&&sa.model.kunai?`<span>Tūriniai kūnai: ${sa.model.kunai}</span>`:""}${lapai.length?`<span>Lapai: ${esc(lapai.join(", "))}</span>`:""}</p>`:""}
      <button class="btn pagr kor-tikr" onclick="Kor.patikrinti()" ${this.tikrina?"disabled":""}>${this.tikrina?"Tikrinu...":"Patikrink mano brėžinį"}</button>
      <small class="kor-tylu">„Dėstytojo akis“ veikia be interneto: rėmelis, kampinis įrašas, šriftas, sluoksniai, matmenys, vaizdai lape.</small>
      ${this.akis?this.akiesSarasas():""}`;
  },
  akiesSarasas(){
    const P=this.akis||[], kl=P.filter(p=>p.lygis==="klaida").length, isp=P.filter(p=>p.lygis==="ispejimas").length;
    return `<div class="kor-akis">
      <p class="kor-akis-sant">${kl?`Klaidų: ${kl}`:"Klaidų nerasta"}${isp?` · įspėjimų: ${isp}`:""}</p>
      <ul>${P.map(p=>`<li class="kor-l-${esc(p.lygis)}"><span class="kor-zyme" aria-hidden="true"></span><div><b>${esc(p.tekstas)}</b>${p.kaip?`<small>${esc(p.kaip)}</small>`:""}</div></li>`).join("")}</ul>
      ${this.turiRakta()&&(kl||isp)?`<button class="btn" onclick="Kor.paaiskinti()">Paaiškink ir padėk ištaisyti</button>`:""}</div>`;
  },
  async patikrinti(irPokalbi){
    if(this.tikrina) return;
    this.tikrina=true; this.piestiSona();
    let r; try{ r=await api("/api/akis",{kalba:INFO.kalba}); }catch(e){ r=null; }
    this.tikrina=false;
    if(r){ this.kont=r; this.akis=r.pastabos||[]; }
    else this.akis=[{lygis:"klaida",tekstas:"Nepavyko patikrinti.",kaip:"Patikrink, ar Brėžly prisijungęs prie AutoCAD (apačioje kairėje)."}];
    this.piestiSona();
    if(irPokalbi&&innerWidth<900) $("#korSonas")?.scrollIntoView({behavior:"smooth",block:"start"});
  },
  paaiskinti(){
    this.keistiRezima("atsiskaitymas");
    this.siusti(I18N.vertimas("Paaiškink „Dėstytojo akies“ pastabas ir pasakyk, ką taisyti pirmiausia."));
  },

  /* ---------- rakto vedlys ir nustatymai ---------- */
  vedlys(){
    const T=(this.nust&&this.nust.tiekejai)||[], dab=(this.nust&&this.nust.tiekejas)||"gemini";
    const t=T.find(x=>x.id===dab)||T[0]||{id:"gemini",pavadinimas:"Google Gemini",rakto_url:"https://aistudio.google.com/apikey",nemokamas:true};
    return `<div class="kor-vedlys">
      <h2>Prijunk nemokamą AI</h2>
      <p>Brėžly nemokamas, todėl AI naudoja tavo paties raktą. Jis lieka tik tavo kompiuteryje.</p>
      <ol class="kor-zingsniai">
        <li><b>Pasirink tiekėją</b>
          <div class="pasir">${T.map(x=>`<button aria-pressed="${x.id===dab}" onclick="Kor.pasirinkti('${x.id}')">${esc(x.pavadinimas)}${x.nemokamas?"":" · mokamas"}</button>`).join("")}</div>
          <small>${t.id==="gemini"?"Rekomenduojamas: nemokamas, skaito PDF užduotis, gerai moka lietuviškai.":t.id==="groq"?"Nemokamas ir greitas, bet PDF neskaito - tik nuotraukas.":"Mokamas: reikia Anthropic sąskaitos su kreditu."}</small></li>
        <li><b>Gauk raktą</b>
          <a class="btn" href="${esc(t.rakto_url)}" target="_blank" rel="noopener">Atidaryti ${esc(t.pavadinimas)}</a>
          <small>Prisijunk, spausk „Create API key“ ir nukopijuok raktą.</small></li>
        <li><b>Įklijuok čia</b>
          <div class="kor-rakto-eil"><input id="korRaktas" type="password" autocomplete="off" spellcheck="false" placeholder="Įklijuok raktą" aria-label="AI raktas">
          <button class="btn pagr" onclick="Kor.issaugotiRakta()">Išsaugoti ir patikrinti</button></div>
          <small id="korRaktoBusena" role="status"></small></li>
      </ol>
      <p class="kor-tylu">Nemokamo Gemini lygio užklausas Google gali naudoti savo produktams tobulinti. Nesiųsk asmeninių duomenų. „Dėstytojo akis“ (dešinėje) veikia ir be AI.</p>
    </div>`;
  },
  async pasirinkti(id){
    try{ this.nust=await api("/api/kor_nustatymai",{tiekejas:id}); }catch(e){}
    this.piestiTurini(); if(rodinys==="nustatymai") rodytiNustatymus();
  },
  async issaugotiRakta(laukas){
    const el=$(laukas||"#korRaktas"), b=$("#korRaktoBusena"), raktas=(el&&el.value||"").trim();
    if(!raktas){ if(b) b.textContent="Įklijuok raktą."; return; }
    if(b) b.textContent="Tikrinu raktą...";
    try{ this.nust=await api("/api/kor_nustatymai",{raktas}); }catch(e){ if(b) b.textContent="Nepavyko išsaugoti."; return; }
    if(el) el.value="";
    let r; try{ r=await api("/api/kor_tikrinti_rakta",{kalba:INFO.kalba}); }catch(e){ r={ok:false,klaida:"Ryšio klaida."}; }
    if(r.ok){ pranesti("AI prijungtas"); if(rodinys==="korepetitorius") this.piestiTurini(); else if(rodinys==="nustatymai") rodytiNustatymus(); }
    else if(b) b.textContent=r.klaida||"Raktas netinka.";
  },
  async pamirsti(){
    try{ this.nust=await api("/api/kor_nustatymai",{raktas:""}); }catch(e){}
    if(rodinys==="nustatymai") rodytiNustatymus(); else this.piestiTurini();
  },
  nustatymuLangas(){ rodytiNustatymus(); setTimeout(()=>document.getElementById("korNust")?.scrollIntoView({behavior:"smooth",block:"start"}),60); },
  async nustatymuBlokas(){
    if(!this.nust){ try{ this.nust=await api("/api/kor_nustatymai",{}); }catch(e){ return ""; } }
    const n=this.nust, T=n.tiekejai||[], t=T.find(x=>x.id===n.tiekejas)||{};
    return `<div class="nust-gr" id="korNust"><h3>AI korepetitorius</h3>
      <p>Raktas saugomas tik šiame kompiuteryje (Dokumentai\\Brezly\\ai.json) ir siunčiamas tik pasirinktam tiekėjui.</p>
      <div class="nust-eil"><div><b>Tiekėjas</b><small>Gemini ir Groq - nemokami, Claude - mokamas.</small></div>
        <div class="pasir">${T.map(x=>`<button aria-pressed="${x.id===n.tiekejas}" onclick="Kor.pasirinkti('${x.id}')">${esc(x.pavadinimas)}</button>`).join("")}</div></div>
      <div class="nust-eil"><div><b>Raktas</b><small>${n.turi_rakta?`Įvestas (…${esc(n.rakto_pabaiga||"")}).`:`Neįvestas. <a href="${esc(t.rakto_url||"#")}" target="_blank" rel="noopener">Gauti raktą</a>`}</small></div>
        ${n.turi_rakta?`<button class="btn" onclick="Kor.pamirsti()">Pamiršti raktą</button>`:""}</div>
      <div class="nust-eil"><div class="kor-rakto-eil"><input id="korRaktasN" type="password" autocomplete="off" spellcheck="false" placeholder="${n.turi_rakta?"Naujas raktas":"Įklijuok raktą"}" aria-label="AI raktas">
        <button class="btn pagr" onclick="Kor.issaugotiRakta('#korRaktasN')">Išsaugoti</button></div></div>
      <small id="korRaktoBusena" role="status"></small>
    </div>`;
  },
};
function rodytiKorepetitoriu(){ Kor.rodyti(); }
