/* Monge 2.1 - AI korepetitorius inžinerinėms programoms: AutoCAD, SOLIDWORKS, Inventor, Revit, Fusion.
   Mokymosi ciklas: tema -> AI paaiškina ir duoda mažą užduotį -> studentas padaro -> „Nubraižiau / Padariau – patikrink“
   (ar Ctrl+Alt+T) -> AI patikrina pagal brėžinį ar modelį ir programos lango nuotrauką.
   „Mato ekraną“: mygtukas „Ekranas“ arba Ctrl+Alt+K bet kurioje programoje -> lango nuotrauka prie klausimo ->
   AI pažymi, kur spausti -> Monge žymes rodo paveikslėlyje ir pačiame ekrane (žiedai ties mygtukais).
   Naudoja brezly.js pagalbines: $, esc, api, sg, nustatytiRodini, pranesti, INFO, miniIjungtas, miniPiesti, langoRezimas.
   Serverio pusė - korepetitorius.py, programos.py, jungtys.py, destytojo_akis.py, brezinio_santrauka.py, ai_tiekejai.py. */
const KAMERA_IKONA=`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M3 8h4l2-3h6l2 3h4v11H3z"/><circle cx="12" cy="13" r="3.5"/></svg>`, SASAGA_IKONA=`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M20 11.5l-8.2 8.2a5 5 0 0 1-7.1-7.1l8.5-8.5a3.3 3.3 0 0 1 4.7 4.7l-8.5 8.5a1.7 1.7 0 0 1-2.4-2.4l7.8-7.8"/></svg>`;
const Kor={
  nust:null, zinutes:[], laukia:false, priedas:null, ekr:null, kont:null, akis:null, tikrina:false, fotografuoja:false,
  rezimas:null, progr:null, pazanga:null, planas:null, pokProg:null, trinti:false,
  REZIMAI:[["mokytis","Mokytis","Veda užuominomis - supranti pats"],
           ["pagalba","Greita pagalba","Trumpai: komanda ir kur spausti"],
           ["atsiskaitymas","Atsiskaitymas","Patikra prieš pateikiant darbą"]],
  GREITI:[["Paaiškink paprasčiau","Paaiškink paprasčiau."],["Kita užduotis","Duok kitą užduotį."]],
  EKR_KLAUSIMAI:[["Kas čia matosi?","Kas čia matosi ir ką tai reiškia?"],["Ką spausti toliau?","Ką spausti toliau? Parodyk."],
                 ["Ar teisingai darau?","Ar teisingai darau? Kas ne taip?"]],
  SKAITO:["autocad","solidworks","inventor"],
  TIPAI:{dalis:"Dalis",surinkimas:"Surinkimas",brezinys:"Brėžinys"},
  MAKS_FAILAS:10*1024*1024,

  programa(){ return (this.nust&&this.nust.programa)||"autocad"; },
  progVardas(id){ id=id||this.programa(); const p=(this.progr||this.nust?.programos||[]).find(x=>x.id===id); return p?p.pavadinimas:"AutoCAD"; },
  skaito(){ return this.SKAITO.includes(this.programa()); },
  patikrink(){ return this.programa()==="autocad"?"Nubraižiau – patikrink":"Padariau – patikrink"; },
  antraste(){ const p=this.programa(); return p==="autocad"?"Klausk apie savo brėžinį":p==="revit"?"Klausk apie savo projektą":"Klausk apie savo modelį"; },
  poantraste(){ return `Mokykis ${this.progVardas()} su AI: paaiškins, duos užduotį, pažiūrės į ekraną ir patikrins, ką padarei.`; },

  async rodyti(){
    nustatytiRodini("korepetitorius"); $("#vPam").textContent="Korepetitorius";
    this.rezimas=this.rezimas||sg("kor_rezimas")||"mokytis";
    if(!this.nust){ try{ this.nust=await api("/api/kor_nustatymai",{}); }catch(e){ this.nust=null; } }
    if(this.nust&&this.pokProg!==this.programa()&&!this.laukia) await this.ikeltiPokalbi();
    if(rodinys!=="korepetitorius") return;
    $("#vidus").innerHTML=`<div class="kor">
      <div class="kor-galva">
        <div><div class="kor-antr"><h1 class="ant1" id="korAntr">${esc(this.antraste())}</h1>
          <kbd class="kor-klav" title="Spartusis klavišas bet kurioje programoje: nufotografuoja langą ir klausia apie jį">Ctrl+Alt+K</kbd></div>
          <p class="po1" id="korPo">${esc(this.poantraste())}</p></div>
        <div class="kor-galvos-mygt"><button class="btn" id="korNaujas" onclick="Kor.isvalyti()" hidden>Naujas pokalbis</button>
          <button class="btn kor-nust-btn" onclick="Kor.nustatymuLangas()" title="AI nustatymai">AI nustatymai</button></div>
      </div>
      <div class="kor-valdikliai">
        <div class="kor-prog" id="korProg" role="group" aria-label="Programa"></div>
        <div class="skirt kor-rez" role="tablist" aria-label="Režimas">${this.REZIMAI.map(([id,p,a])=>
          `<button role="tab" aria-selected="${this.rezimas===id}" class="${this.rezimas===id?"akt":""}" onclick="Kor.keistiRezima('${id}')" title="${esc(a)}">${esc(p)}</button>`).join("")}</div>
      </div>
      <div class="kor-tinklas">
        <section class="kor-pokalbis" aria-label="Pokalbis"><div id="korTurinys"></div></section>
        <section class="kor-sonas" aria-label="Tavo darbas"><div id="korSonas"></div></section>
      </div></div>`;
    this.piestiProgramas(); this.piestiSona(); this.piestiTurini();
    if(typeof piestiApacia==="function") piestiApacia();
    this.atnaujintiProgramas();
  },
  turiRakta(){ return !!(this.nust&&this.nust.turi_rakta); },
  tiekejoVardas(){ const t=(this.nust?.tiekejai||[]).find(x=>x.id===this.nust?.tiekejas); return t?t.pavadinimas:"AI"; },

  keistiRezima(id){
    this.rezimas=id; sg("kor_rezimas",id);
    document.querySelectorAll(".kor-rez button").forEach((b,i)=>{ const ak=this.REZIMAI[i][0]===id; b.classList.toggle("akt",ak); b.setAttribute("aria-selected",ak); });
    this.piestiZinutes();
    api("/api/kor_nustatymai",{rezimas:id}).catch(()=>{});
  },

  /* ---------- programa ---------- */
  piestiProgramas(){
    const el=$("#korProg"); if(!el) return;
    const P=this.progr||(this.nust&&this.nust.programos)||[];
    el.innerHTML=P.map(p=>`<button aria-pressed="${p.id===this.programa()}" onclick="Kor.keistiPrograma('${esc(p.id)}')"
      ${p.veikia?`title="${esc(p.pavadinimas)} atidarytas"`:""}>${p.veikia?`<i class="kor-veikia" aria-hidden="true"></i>`:""}<span translate="no">${esc(p.pavadinimas)}</span></button>`).join("");
  },
  async atnaujintiProgramas(){
    let r; try{ r=await api("/api/programos",{}); }catch(e){ return; }
    if(!r.ok) return;
    this.progr=r.programos;
    /* pirmą kartą - pasirenkam programą, kuri atidaryta */
    if(this.nust&&!this.nust.programa_pasirinkta&&r.virsuje&&r.virsuje!==this.programa()) await this.keistiPrograma(r.virsuje,true);
    else this.piestiProgramas();
    if(this.programa()!=="autocad") this.busenosJuosta();
  },
  async keistiPrograma(id,tyliai){
    if(id===this.programa()&&this.nust?.programa_pasirinkta) return;
    let n; try{ n=await api("/api/kor_nustatymai",{programa:id}); }catch(e){ return; }
    if(!n||!n.ok) return;
    this.nust=n; this.kont=null; this.akis=null;
    if(!this.laukia) await this.ikeltiPokalbi();
    const po=$("#korPo"); if(po) po.textContent=this.poantraste(); const an=$("#korAntr"); if(an) an.textContent=this.antraste();
    this.piestiProgramas(); this.piestiSona();
    const iv=$("#korIvestis"), tekstas=iv?iv.value:"";
    if(rodinys==="korepetitorius") this.piestiTurini();
    const iv2=$("#korIvestis"); if(iv2&&tekstas) iv2.value=tekstas;
    if(id==="autocad") tikrintiBusena(); else this.busenosJuosta();
    piestiApacia();
    if(!tyliai) pranesti(`Mokomės: ${this.progVardas()}`);
  },
  /* apatinė juosta: kai mokomasi ne AutoCAD - rodom tos programos būseną */
  busenosJuosta(){
    const b=$("#busena"); if(!b||this.programa()==="autocad") return;
    const p=(this.progr||[]).find(x=>x.id===this.programa()), vardas=this.progVardas(), veikia=!!(p&&p.veikia);
    b.className="busena "+(veikia?"gerai":"ispejimas"); $("#vTsk").className="v-tsk "+(veikia?"gerai":"ispejimas");
    b.querySelector(".txt").textContent=veikia?`${vardas} · atidarytas`:`${vardas} neatidarytas`;
    const m=b.querySelector("button"); if(m) m.hidden=true;
    $("#busenaInfo")?.classList.add("hidden");
  },

  /* ---------- pokalbio sritis ---------- */
  piestiTurini(){
    const t=$("#korTurinys"); if(!t) return;
    if(!this.turiRakta()){ t.innerHTML=this.vedlys(); return; }
    t.innerHTML=`<div class="kor-zinutes" id="korZinutes" aria-live="polite"></div>
      <div class="kor-ivestis">
        <div class="kor-priedas" id="korPriedas" hidden></div>
        <div class="kor-ekr-kl" id="korEkrKl" hidden></div>
        <div class="kor-eil">
          <textarea id="korIvestis" rows="1" placeholder="Klausk Monge" aria-label="Klausimas korepetitoriui"
            onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();Kor.siusti();}" oninput="Kor.aukstis(this)"></textarea>
          <button class="btn kor-ekr-btn" id="korEkrBtn" onclick="Kor.ekranas()" title="Nufotografuoti ${esc(this.progVardas())} langą ir paklausti (Ctrl+Alt+K)">${KAMERA_IKONA}<span>Ekranas</span></button>
          <label class="btn kor-prisegti" title="Pridėti užduotį (PDF arba nuotrauką)">${SASAGA_IKONA}<span>Užduotis</span>
            <input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,application/pdf,image/png,image/jpeg,image/webp" onchange="Kor.prisegti(this)" hidden></label>
          <button class="btn pagr" id="korSiusti" onclick="Kor.siusti()">Siųsti</button>
        </div>
        <small class="kor-pastaba">Atsako ${esc(this.tiekejoVardas())}. Monge AI siunčia tik tavo klausimą, darbo santrauką, pridėtą failą ir lango nuotrauką, jei ją pridėjai. Pokalbis saugomas tik šiame kompiuteryje.</small>
      </div>`;
    this.piestiZinutes(); this.piestiPrieda();
    setTimeout(()=>$("#korIvestis")?.focus(),50);
  },
  aukstis(el){ el.style.height="auto"; el.style.height=Math.min(el.scrollHeight,160)+"px"; },

  piestiZinutes(){
    const z=$("#korZinutes"); if(!z) return;
    const naujas=$("#korNaujas"); if(naujas) naujas.hidden=!this.zinutes.length||this.laukia;
    const P=esc(this.progVardas());
    if(!this.zinutes.length&&!this.laukia){
      const temos=this.temos(), dab=this.dabartine();
      z.innerHTML=`<div class="kor-tuscia">
        <h2>Ką nori išmokti ${P}?</h2>
        <p class="kor-tylu">Pasirink temą: paaiškinsiu esmę, duosiu mažą užduotį ir patikrinsiu, ką padarei.</p>
        <ol class="kor-temos" aria-label="Temos eilės tvarka">${temos.map(t=>`<li><button class="kor-tema${t.ismokta?" ismokta":""}" onclick="Kor.tema('${esc(t.id)}')"
          ${t.ismokta?`aria-label="${esc(t.pavadinimas)} (išmokta)"`:""}>${esc(t.pavadinimas)}</button></li>`).join("")}</ol>
        <div class="kor-pradzios">${dab?`
          <button class="kor-pr kor-pr-testi" onclick="Kor.tema('${esc(dab.id)}')"><b>Tęsti: ${esc(dab.pavadinimas)}</b><span>Ten, kur baigei. Išmokta ${this.pazanga.ismokta} iš ${this.pazanga.is_viso} temų</span></button>`:""}
          <button class="kor-pr" onclick="Kor.tema('nulis')"><b>Mokytis nuo nulio</b><span>Niekada nedirbai su ${P} - pradėsim nuo pirmo failo</span></button>
          <button class="kor-pr" onclick="Kor.ekranas()"><b>Pažiūrėk į mano ekraną</b><span>Nufotografuosiu ${P} langą ir parodysiu, kur spausti. Iš programos - Ctrl+Alt+K</span></button>
          <button class="kor-pr" onclick="document.querySelector('.kor-prisegti input').click()"><b>Įkelk užduotį</b><span>PDF ar nuotrauka - gausi planą žingsniais</span></button>
          <button class="kor-pr" onclick="Kor.patikrinti(true)"><b>Patikrink mano darbą</b><span>${this.skaito()?"Dėstytojo akimis, prieš atsiskaitymą":"Pagal lango nuotrauką, prieš atsiskaitymą"}</span></button>
        </div></div>`;
      z.scrollTop=0;
      return;
    }
    z.innerHTML=this.zinutes.map((m,i)=>m.role==="user"
      ? `<div class="kor-z kor-man"><div class="kor-burb">${m.ekranas?`<img class="kor-ekr-maz" src="${esc(m.ekranas)}" alt="${esc(m.ekrPav||"Lango nuotrauka")}">`:""}${m.priedas?`<span class="kor-failas">${esc(m.priedas)}</span>`:""}${m.tekstas?`<span>${esc(m.tekstas)}</span>`:""}</div></div>`
      : m.klaida
        ? `<div class="kor-z kor-ai"><div class="kor-burb kor-klaida"><b>Nepavyko</b><span>${esc(m.klaida)}</span>
            ${m.kodas==="raktas"||m.kodas==="limitas"||m.kodas==="modelis"?`<button class="btn" onclick="Kor.nustatymuLangas()">AI nustatymai</button>`:`<button class="btn" onclick="Kor.kartoti()">Bandyti dar kartą</button>`}</div></div>`
        : `<div class="kor-z kor-ai"><div class="kor-burb" translate="no"><div class="kor-ai-galva" aria-hidden="true"><i></i>monge<span>${P}</span></div>${this.md(m.tekstas)}${m.ekranas&&m.zymes&&m.zymes.length?this.ekrFigura(m,i):""}</div></div>`).join("")
      + (this.laukia?`<div class="kor-z kor-ai"><div class="kor-burb kor-galvoja" role="status"><i></i><i></i><i></i><span>Galvoju...</span></div></div>`:"")
      + this.greitiHtml();
    z.scrollTop=z.scrollHeight;
  },
  /* Lango nuotrauka su AI žymėmis (1, 2, 3 - spaudimo eilė) */
  ekrFigura(m,i){
    return `<figure class="kor-ekr"><div class="kor-ekr-v"><img src="${esc(m.ekranas)}" alt="${esc(m.ekrPav||"Lango nuotrauka")} su žymėmis">
      ${m.zymes.map(z=>`<span class="kor-ekr-z" style="left:${Number(z.x)/10}%;top:${Number(z.y)/10}%" aria-hidden="true">${Number(z.nr)}</span>`).join("")}</div>
      <figcaption><ol class="kor-ekr-sar">${m.zymes.map(z=>`<li>${esc(z.pavadinimas||"Čia")}</li>`).join("")}</ol>
      ${m.ekranasId?`<button class="btn" onclick="Kor.rodytiEkrane(${i})">Parodyk ekrane</button>`:""}</figcaption></figure>`;
  },
  /* Po AI atsakymo „Mokytis“ režime - mokymosi ciklo mygtukai */
  greitiHtml(){
    const pask=this.zinutes[this.zinutes.length-1];
    if(this.laukia||!pask||pask.role!=="assistant"||pask.klaida||this.rezimas!=="mokytis") return "";
    return `<div class="kor-greiti"><button class="btn pagr" onclick="Kor.nubraiziau()" title="Arba Ctrl+Alt+T programoje">${esc(this.patikrink())}</button>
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
    const t=this.temos().find(x=>x.id===id), P=this.progVardas();
    this.siusti(id==="nulis"||!t?I18N.vertimas(`Noriu išmokti ${P} nuo nulio.`):I18N.vertimas(`Išmokyk mane: ${t.pavadinimas}.`),
                {tema:id==="nulis"?(this.temos()[0]||{}).id:id});
  },
  /* „Nubraižiau / Padariau – patikrink“: mygtukas, mini kortelė ir Ctrl+Alt+T programoje.
     Ne AutoCAD - pridedama ir programos lango nuotrauka. */
  async nubraiziau(){
    if(rodinys!=="korepetitorius"&&!miniIjungtas()) await this.rodyti();
    if(!this.nust){ try{ this.nust=await api("/api/kor_nustatymai",{}); }catch(e){} }
    if(!this.turiRakta()){ if(rodinys!=="korepetitorius") await this.rodyti(); pranesti("Pirma prijunk nemokamą AI."); return; }
    if(this.laukia) return;
    if(this.programa()!=="autocad"&&!this.ekr) await this.ekranas(true);
    this.siusti(I18N.vertimas(this.patikrink()+"."));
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
    const dalys=[];
    if(this.fotografuoja) dalys.push(`<span class="kor-failas" role="status">Fotografuoju langą...</span>`);
    if(this.ekr) dalys.push(`<span class="kor-ekr-cip"><img src="${esc(this.ekr.src)}" alt=""><span>${esc(this.ekr.pav)}</span></span><button class="kor-x" onclick="Kor.ekr=null;Kor.piestiPrieda()" aria-label="Pašalinti lango nuotrauką">✕</button>`);
    if(this.priedas) dalys.push(`<span class="kor-failas">${esc(this.priedas.vardas)}</span><button class="kor-x" onclick="Kor.priedas=null;Kor.piestiPrieda()" aria-label="Pašalinti failą">✕</button>`);
    p.hidden=!dalys.length; p.innerHTML=dalys.join("");
    const kl=$("#korEkrKl");
    if(kl){ kl.hidden=!this.ekr||this.laukia;
      kl.innerHTML=this.ekr?this.EKR_KLAUSIMAI.map(([pv],i)=>`<button class="btn" onclick="Kor.siusti(I18N.vertimas(Kor.EKR_KLAUSIMAI[${i}][1]))">${esc(pv)}</button>`).join(""):""; }
    const iv=$("#korIvestis"); if(iv) iv.placeholder=this.ekr?"Ko nori paklausti apie šį langą?":"Klausk Monge";
    const eb=$("#korEkrBtn"); if(eb) eb.disabled=this.fotografuoja;
  },

  /* ---------- „Mato ekraną“ ---------- */
  async ekranas(tyliai){
    if(this.fotografuoja) return false;
    if(!this.turiRakta()){ if(!tyliai) pranesti("Pirma prijunk nemokamą AI."); return false; }
    this.fotografuoja=true; this.piestiPrieda();
    let r; try{ r=await api("/api/ekranas",{programa:this.programa(),kalba:INFO.kalba}); }catch(e){ r={ok:false,klaida:"Ryšio su Monge klaida."}; }
    this.fotografuoja=false;
    if(!r.ok){ this.piestiPrieda(); pranesti(r.klaida||"Nepavyko nufotografuoti lango."); return false; }
    await this.priimtiEkrana(r);
    return true;
  },
  async priimtiEkrana(r){
    this.ekr={id:r.id, src:`data:${r.tipas};base64,${r.duomenys}`, pav:`${r.pavadinimas} lango nuotrauka`};
    if(r.programa&&r.programa!=="kita"&&r.programa!==this.programa()) await this.keistiPrograma(r.programa,true);
    this.piestiPrieda(); $("#korIvestis")?.focus();
  },
  /* Ctrl+Alt+K bet kurioje programoje: serveris jau nufotografavo langą ir parodė Monge */
  async isKlaviso(id){
    if(miniIjungtas()) await langoRezimas("kompaktiskas",true);
    if(rodinys!=="korepetitorius") await this.rodyti();
    if(!this.turiRakta()){ pranesti("Pirma prijunk nemokamą AI - tada Ctrl+Alt+K parodys man tavo langą."); return; }
    let r; try{ r=await api("/api/ekranas_gauti",{id}); }catch(e){ r={ok:false}; }
    if(!r.ok){ pranesti(r.klaida||"Nepavyko gauti lango nuotraukos."); return; }
    await this.priimtiEkrana(r);
    pranesti(`Matau ${r.pavadinimas} langą - klausk.`);
  },
  async rodytiEkrane(i,tyliai){
    const m=this.zinutes[i]; if(!m||!m.ekranasId||!(m.zymes||[]).length) return;
    let r; try{ r=await api("/api/ekranas_rodyti",{id:m.ekranasId,zymes:m.zymes,kalba:INFO.kalba}); }catch(e){ r={ok:false}; }
    if(!r.ok&&!tyliai) pranesti(r.klaida||"Nepavyko parodyti ekrane.");
  },

  async kontekstas(){
    const pr=this.programa();
    if(pr==="autocad"){ try{ this.kont=await api("/api/kor_kontekstas",{kalba:INFO.kalba}); }catch(e){ this.kont=null; } }
    else if(this.skaito()){ try{ this.kont=await api("/api/jungtis",{programa:pr,kalba:INFO.kalba}); }catch(e){ this.kont=null; } }
    else this.kont={programa:pr,neskaito:true,santrauka:null};
    this.piestiSona(); return this.kont;
  },
  async siusti(tekstas,papild){
    if(this.laukia) return;
    const ivestis=$("#korIvestis");
    tekstas=String(tekstas??(ivestis?ivestis.value:"")).trim();
    const priedas=this.priedas, ekr=this.ekr;
    if(!tekstas&&!priedas&&!ekr) return;
    if(ivestis){ ivestis.value=""; this.aukstis(ivestis); }
    this.zinutes.push({role:"user",tekstas,priedas:priedas&&priedas.vardas,ekranas:ekr&&ekr.src,ekrPav:ekr&&ekr.pav});
    this.priedas=null; this.ekr=null; this.laukia=true; this.piestiPrieda(); this.paskutinis={tekstas,priedas,ekr}; this.piestiZinutes(); this.mygtukas();
    if(miniIjungtas()) miniPiesti();
    const pr=this.programa(), k=await this.kontekstas();
    const kontekstas=k&&k.santrauka?{programa:pr,santrauka:k.santrauka,pastabos:k.pastabos}:{programa:pr,santrauka:null};
    let r;
    try{ r=await api("/api/kor_klausti",{tekstas,rezimas:this.rezimas,kontekstas,priedas,kalba:INFO.kalba,programa:pr,ekranas_id:ekr?ekr.id:0,
                                          tema:(papild&&papild.tema)||""}); }
    catch(e){ r={ok:false,kodas:"tinklas",klaida:"Ryšio su Monge klaida. Pabandyk dar kartą."}; }
    this.laukia=false;
    if(r.ok) this.priimtiPazanga(r);
    this.zinutes.push(r.ok?{role:"assistant",tekstas:r.atsakymas,zymes:r.zymes||[],ekranas:ekr&&ekr.src,ekranasId:ekr&&ekr.id,ekrPav:ekr&&ekr.pav}
                          :{role:"assistant",klaida:r.klaida||"Nepavyko gauti atsakymo.",kodas:r.kodas});
    if(rodinys==="korepetitorius"){ this.piestiZinutes(); this.mygtukas(); this.piestiPrieda(); if(r.ok) this.piestiSona(); }
    if(miniIjungtas()) miniPiesti();
    if(r.ok&&ekr&&(r.zymes||[]).length) this.rodytiEkrane(this.zinutes.length-1,true);
  },
  kartoti(){
    const p=this.paskutinis; if(!p) return;
    this.zinutes=this.zinutes.slice(0,-2); this.priedas=p.priedas||null; this.ekr=p.ekr||null; this.siusti(p.tekstas);
  },
  mygtukas(){ const b=$("#korSiusti"); if(b){ b.disabled=this.laukia; b.textContent=this.laukia?"Galvoju...":"Siųsti"; } },
  async isvalyti(){
    this.zinutes=[]; this.priedas=null; this.ekr=null; this.planas=null;
    await api("/api/kor_isvalyti",{programa:this.programa()}).catch(()=>{});
    this.piestiZinutes(); this.piestiPrieda(); this.piestiSona();
  },

  /* ---------- mokymosi kelias: pažanga, pokalbis tarp paleidimų, užduoties planas ---------- */
  temos(){ return (this.pazanga&&this.pazanga.temos)||(this.nust&&this.nust.temos)||[]; },
  dabartine(){ const id=this.pazanga&&this.pazanga.dabartine; return id?this.temos().find(t=>t.id===id):null; },
  async ikeltiPokalbi(){
    const pr=this.programa();
    let r; try{ r=await api("/api/kor_pokalbis",{programa:pr}); }catch(e){ return; }
    if(!r||!r.ok||pr!==this.programa()) return;
    this.zinutes=(r.zinutes||[]).map(z=>({...z})); this.planas=r.planas||null; this.pazanga=r.pazanga||null; this.pokProg=pr;
  },
  priimtiPazanga(r){
    if(r.pazanga) this.pazanga=r.pazanga;
    if(r.planas!==undefined) this.planas=r.planas;
    const iv=r.ivykiai||{};
    (iv.ismokta||[]).forEach(p=>pranesti(`Išmokta: ${p} ✓`));
    if(iv.planas) pranesti("Užduoties planas – šone, pažymėk, ką padarei");
  },
  async ismokta(id,taip){
    let r; try{ r=await api("/api/kor_pazanga",{programa:this.programa(),tema:id,ismokta:!!taip}); }catch(e){ r=null; }
    if(r&&r.ok) this.pazanga=r.pazanga;
    this.piestiSona(); if(!this.zinutes.length) this.piestiZinutes();
  },
  async punktas(nr,taip){
    let r; try{ r=await api("/api/kor_pazanga",{programa:this.programa(),punktas:nr,atlikta:!!taip}); }catch(e){ r=null; }
    if(r&&r.ok) this.planas=r.planas;
    this.piestiSona();
  },
  async istrintiPlana(){
    let r; try{ r=await api("/api/kor_pazanga",{programa:this.programa(),planas_istrinti:true}); }catch(e){ r=null; }
    if(r&&r.ok) this.planas=null;
    this.piestiSona();
  },
  planoHtml(){
    const pl=this.planas; if(!pl||!(pl.punktai||[]).length) return "";
    const n=pl.punktai.filter(p=>p.atlikta).length;
    return `<div class="kor-blokas kor-planas">
      <div class="kor-blok-galva"><h2 class="kor-s-ant">Užduoties planas</h2><span class="kor-skaic">${n}/${pl.punktai.length}</span></div>
      <p class="kor-tylu kor-plano-pav" translate="no">${esc(pl.pavadinimas||"")}</p>
      <ul class="kor-varneles">${pl.punktai.map((p,i)=>`<li><label class="kor-varn${p.atlikta?" atlikta":""}">
        <input type="checkbox" ${p.atlikta?"checked":""} onchange="Kor.punktas(${i+1},this.checked)">
        <span><span class="kor-vt" translate="no">${esc(p.tekstas)}</span>${p.atlikta&&p.kas==="ai"?`<small>Patikrino AI</small>`:""}</span></label></li>`).join("")}</ul>
      <button class="btn kor-mazas" onclick="Kor.istrintiPlana()">Pašalinti planą</button></div>`;
  },
  kelioHtml(){
    const v=this.pazanga; if(!v||!(v.temos||[]).length) return "";
    const dab=this.dabartine(), proc=Math.round(100*v.ismokta/Math.max(1,v.is_viso));
    return `<div class="kor-blokas kor-kelias">
      <div class="kor-blok-galva"><h2 class="kor-s-ant">Mokymosi kelias</h2><span class="kor-skaic">${v.ismokta}/${v.is_viso}</span></div>
      <div class="kor-juosta" role="progressbar" aria-label="Išmoktos temos" aria-valuemin="0" aria-valuemax="${v.is_viso}" aria-valuenow="${v.ismokta}"><i style="width:${proc}%"></i></div>
      ${dab&&this.turiRakta()&&this.zinutes.length?`<button class="btn pagr kor-testi" onclick="Kor.tema('${esc(dab.id)}')">Tęsti: ${esc(dab.pavadinimas)}</button>`:""}
      <details class="kor-temu-sar"><summary>Visos temos</summary>
        <ul class="kor-varneles">${v.temos.map(t=>`<li><label class="kor-varn${t.ismokta?" atlikta":""}">
          <input type="checkbox" ${t.ismokta?"checked":""} onchange="Kor.ismokta('${esc(t.id)}',this.checked)">
          <span>${esc(t.pavadinimas)}${t.ismokta&&t.kas==="ai"?`<small>Patvirtino AI</small>`:""}</span></label></li>`).join("")}</ul>
        <small class="kor-tylu">Varneles uždeda AI, kai teisingai padarai temos užduotis. Gali jas pakeisti ir pats.</small></details></div>`;
  },
  async istrintiViska(btn){
    if(!this.trinti){ this.trinti=true; if(btn) btn.textContent="Tikrai ištrinti?"; setTimeout(()=>{ this.trinti=false; if(btn&&btn.isConnected) btn.textContent="Ištrinti viską"; },4000); return; }
    this.trinti=false;
    try{ await api("/api/kor_isvalyti",{viskas:true}); }catch(e){ pranesti("Nepavyko ištrinti."); return; }
    this.zinutes=[]; this.planas=null; this.pazanga=null; this.pokProg=null;
    pranesti("Pokalbiai ir pažanga ištrinti");
    if(rodinys==="nustatymai") rodytiNustatymus();
  },

  /* ---------- šoninė: tavo darbas ir „Dėstytojo akis“ ---------- */
  piestiSona(){
    const s=$("#korSonas"); if(!s) return;
    const pr=this.programa(), P=esc(this.progVardas()), k=this.kont, sa=k&&k.santrauka;
    if(pr==="autocad"){
      const busena=!k?"Dar netikrinta":!k.prisijungta?"AutoCAD neprijungtas":!sa?"Brėžinys neatidarytas":sa.failas;
      const lapai=sa?(sa.lapai||[]).filter(l=>(l.turinys??l.objektai)>0).map(l=>l.vardas):[];
      s.innerHTML=`${this.planoHtml()}<div class="kor-blokas"><h2 class="kor-s-ant">Tavo brėžinys</h2>
        <p class="kor-busena ${sa?"yra":""}" ${sa?'translate="no"':""}>${esc(busena)}</p>
        ${sa?`<p class="kor-s-info">${sa.model&&sa.model.kunai?`<span>Tūriniai kūnai: ${sa.model.kunai}</span>`:""}${lapai.length?`<span>Lapai: ${esc(lapai.join(", "))}</span>`:""}</p>`:""}
        <button class="btn pagr kor-tikr" onclick="Kor.patikrinti()" ${this.tikrina?"disabled":""}>${this.tikrina?"Tikrinu...":"Patikrink mano brėžinį"}</button>
        <small class="kor-tylu">„Dėstytojo akis“ veikia be interneto: rėmelis, kampinis įrašas, šriftas, sluoksniai, matmenys, vaizdai lape.</small>
        ${this.akis?this.akiesSarasas():""}</div>${this.kelioHtml()}`;
      return;
    }
    if(this.skaito()){
      const busena=!k?"Dar netikrinta":!k.prisijungta?(k.klaida||`${this.progVardas()} neatidarytas`):!sa?"Failas neatidarytas":sa.failas;
      const nb=sa?(sa.eskizai||[]).filter(e=>e.busena!=="pilnai").length:0;
      const info=sa?[this.TIPAI[sa.tipas]||"", (sa.eskizai||[]).length?`Eskizai: ${sa.eskizai.length}`+(nb?`, neapibrėžtų: ${nb}`:""):"",
        (sa.elementai||[]).length?`Elementai: ${sa.elementai.length}`:"", sa.medziaga?`Medžiaga: ${sa.medziaga}`:"",
        (sa.lapai||[]).length?`Lapai: ${sa.lapai.map(l=>l.vardas).join(", ")}`:""].filter(Boolean):[];
      s.innerHTML=`${this.planoHtml()}<div class="kor-blokas"><h2 class="kor-s-ant">Tavo modelis</h2>
        <p class="kor-busena ${sa?"yra":""}" ${sa?'translate="no"':""}>${esc(busena)}</p>
        ${info.length?`<p class="kor-s-info">${info.map(t=>`<span>${esc(t)}</span>`).join("")}</p>`:""}
        <button class="btn pagr kor-tikr" onclick="Kor.patikrinti()" ${this.tikrina?"disabled":""}>${this.tikrina?"Tikrinu...":"Patikrink mano darbą"}</button>
        <small class="kor-tylu">„Dėstytojo akis“ skaito modelį tiesiai iš ${P}: eskizus, elementus, medžiagą, brėžinio lapus.</small>
        ${this.akis?this.akiesSarasas():""}</div>${this.kelioHtml()}`;
      return;
    }
    s.innerHTML=`${this.planoHtml()}<div class="kor-blokas"><h2 class="kor-s-ant">Tavo darbas</h2>
      <p class="kor-busena">${P} matau per lango nuotrauką</p>
      <button class="btn pagr kor-tikr" onclick="Kor.patikrinti()">Patikrink pagal ekraną</button>
      <small class="kor-tylu">Atsidaryk savo darbą ${P} ir spausk: Monge nufotografuos langą, o AI pasakys, ką taisyti. Modelio skaitymas ${P} - vėlesnėje versijoje.</small></div>${this.kelioHtml()}`;
  },
  akiesSarasas(){
    const P=this.akis||[], kl=P.filter(p=>p.lygis==="klaida").length, isp=P.filter(p=>p.lygis==="ispejimas").length;
    return `<div class="kor-akis">
      <p class="kor-akis-sant">${kl?`Klaidų: ${kl}`:"Klaidų nerasta"}${isp?` · įspėjimų: ${isp}`:""}</p>
      <ul>${P.map(p=>`<li class="kor-l-${esc(p.lygis)}"><span class="kor-zyme" aria-hidden="true"></span><div><b>${esc(p.tekstas)}</b>${p.kaip?`<small>${esc(p.kaip)}</small>`:""}</div></li>`).join("")}</ul>
      ${this.turiRakta()&&(kl||isp)?`<button class="btn" onclick="Kor.paaiskinti()">Paaiškink ir padėk ištaisyti</button>`:""}</div>`;
  },
  async patikrinti(irPokalbi){
    if(!this.SKAITO.includes(this.programa())){          // Revit, Fusion: patikra pagal lango nuotrauką
      if(!this.turiRakta()){ pranesti("Pirma prijunk nemokamą AI."); return; }
      if(this.laukia) return;
      this.keistiRezima("atsiskaitymas");
      if(!this.ekr&&!(await this.ekranas(true))) return;
      this.siusti(I18N.vertimas("Patikrink mano darbą pagal ekraną: ką taisyti prieš atsiskaitymą?"));
      return;
    }
    if(this.tikrina) return;
    this.tikrina=true; this.piestiSona();
    const pr=this.programa(), P=this.progVardas();
    let r; try{ r=await api(pr==="autocad"?"/api/akis":"/api/jungtis",{programa:pr,kalba:INFO.kalba}); }catch(e){ r=null; }
    this.tikrina=false;
    if(r&&pr!=="autocad"&&!r.santrauka)
      r.pastabos=[{lygis:"klaida",tekstas:r.prisijungta?"Failas neatidarytas.":(r.klaida||`${P} neatidarytas.`),
                   kaip:`Atidaryk ${P} ir savo darbo failą, tada spausk „Patikrink“ dar kartą.`}];
    if(r){ this.kont=r; this.akis=r.pastabos||[]; }
    else this.akis=[{lygis:"klaida",tekstas:"Nepavyko patikrinti.",kaip:`Patikrink, ar ${P} atidarytas ir Monge veikia.`}];
    this.piestiSona();
    if(irPokalbi&&innerWidth<900) $("#korSonas")?.scrollIntoView({behavior:"smooth",block:"start"});
  },
  paaiskinti(){
    this.keistiRezima("atsiskaitymas");
    this.siusti(I18N.vertimas("Paaiškink „Dėstytojo akies“ pastabas ir pasakyk, ką taisyti pirmiausia."));
  },

  /* ---------- rakto vedlys ir nustatymai ---------- */
  vedlys(){
    const T=(this.nust&&this.nust.tiekejai)||[], dab=(this.nust&&this.nust.tiekejas)||"monge";
    const t=T.find(x=>x.id===dab)||T[0]||{id:"gemini",pavadinimas:"Google Gemini",rakto_url:"https://aistudio.google.com/apikey",nemokamas:true};
    return `<div class="kor-vedlys">
      <h2>Prijunk nemokamą AI</h2>
      <p>Šiam tiekėjui reikia tavo paties rakto - jis lieka tik tavo kompiuteryje. Arba pasirink Monge AI: jis veikia be rakto.</p>
      <ol class="kor-zingsniai">
        <li><b>Pasirink tiekėją</b>
          <div class="pasir">${T.map(x=>`<button aria-pressed="${x.id===dab}" onclick="Kor.pasirinkti('${x.id}')">${esc(x.pavadinimas)}${x.nemokamas?"":" · mokamas"}</button>`).join("")}</div>
          <small>${t.id==="monge"?"Nemokamas ir be rakto - spausk jį ir gali klausti iškart.":t.id==="gemini"?"Nemokamas su savo raktu, skaito PDF užduotis, gerai moka lietuviškai.":t.id==="groq"?"Nemokamas ir greitas, bet PDF neskaito - tik nuotraukas.":"Mokamas: reikia Anthropic sąskaitos su kreditu."}</small></li>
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
    const tiekejai=`<div class="nust-eil"><div><b>Tiekėjas</b><small>Monge AI veikia be rakto. Gemini ir Groq - nemokami su savo raktu, Claude - mokamas.</small></div>
        <div class="pasir">${T.map(x=>`<button aria-pressed="${x.id===n.tiekejas}" onclick="Kor.pasirinkti('${x.id}')">${esc(x.pavadinimas)}</button>`).join("")}</div></div>`;
    const pokalbiai=`<div class="nust-eil"><div><b>Pokalbiai ir pažanga</b><small>Saugomi tik šiame kompiuteryje (Dokumentai\\Monge\\pokalbiai), kartu su lango nuotraukomis ir įkeltomis užduotimis.</small></div>
        <button class="btn" onclick="Kor.istrintiViska(this)">Ištrinti viską</button></div>`;
    if(n.be_rakto) return `<div class="nust-gr" id="korNust"><h3>AI korepetitorius</h3>
      <p>Monge AI - nemokamas ir be rakto. Klausimai ir lango nuotraukos per Monge tarpininką siunčiami Groq. Groq jų nenaudoja modeliams mokyti ir niekur jų neskelbia.</p>
      ${tiekejai}
      <div class="nust-eil"><div><b>Raktas</b><small>Nereikia. Jei Monge AI dienos limitas baigsis arba reikia PDF skaitymo - pasirink Gemini ir įvesk savo nemokamą raktą.</small></div></div>
      ${pokalbiai}
    </div>`;
    return `<div class="nust-gr" id="korNust"><h3>AI korepetitorius</h3>
      <p>Raktas saugomas tik šiame kompiuteryje (Dokumentai\\Monge\\ai.json) ir siunčiamas tik pasirinktam tiekėjui.</p>
      ${tiekejai}
      <div class="nust-eil"><div><b>Raktas</b><small>${n.turi_rakta?`Įvestas (…${esc(n.rakto_pabaiga||"")}).`:`Neįvestas. <a href="${esc(t.rakto_url||"#")}" target="_blank" rel="noopener">Gauti raktą</a>`}</small></div>
        ${n.turi_rakta?`<button class="btn" onclick="Kor.pamirsti()">Pamiršti raktą</button>`:""}</div>
      <div class="nust-eil"><div class="kor-rakto-eil"><input id="korRaktasN" type="password" autocomplete="off" spellcheck="false" placeholder="${n.turi_rakta?"Naujas raktas":"Įklijuok raktą"}" aria-label="AI raktas">
        <button class="btn pagr" onclick="Kor.issaugotiRakta('#korRaktasN')">Išsaugoti</button></div></div>
      <small id="korRaktoBusena" role="status"></small>
      ${pokalbiai}
    </div>`;
  },
};
function rodytiKorepetitoriu(){ Kor.rodyti(); }
