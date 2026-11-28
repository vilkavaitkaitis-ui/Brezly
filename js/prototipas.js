/* Brėžly JS - ryšio su AutoCAD prototipas (PLAN_JS.md, 1 etapas).
 *
 * Patikrina 4 dalykus, kurių reikia Brėžly programai:
 *   1. prisijungti prie atidaryto AutoCAD (COM per winax);
 *   2. perskaityti brėžinio objektus (linijos, apskritimai, lankai, polilinijos) ir kiek tai užtrunka;
 *   3. nubrėžti liniją (naujame brėžinyje - tavo brėžinių neliečia);
 *   4. pagauti komandos pradžią ir pabaigą (įvykiai; atsarginis būdas - CMDNAMES apklausa).
 * Rezultatas - ataskaita.txt šalia šio failo.
 *
 * Paleidimas: PALEISTI.bat (arba: node prototipas.js). Bandymui be AutoCAD: node prototipas.js --imitacija
 */
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const LAUKTI_KOMANDOS_S = 45;
const TIKRINAMI_TIPAI = new Set(["AcDbLine", "AcDbPolyline", "AcDbArc", "AcDbCircle"]);

const miegoti = ms => new Promise(r => setTimeout(r, ms));

/* ---------- ataskaita ---------- */
function naujaAtaskaita(spausdinti) {
  const eil = [], rez = {};
  return {
    rez,
    rasyti(t) { eil.push(t); spausdinti(t); },
    zingsnis(nr, pav, gerai, smulkiau) {
      rez[nr] = !!gerai;
      this.rasyti(`${gerai ? "[GERAI]" : "[NEPAVYKO]"} ${nr}. ${pav}${smulkiau ? " - " + smulkiau : ""}`);
    },
    tekstas() { return eil.join("\r\n") + "\r\n"; },
  };
}

/* ---------- AutoCAD versijos iš registro (kaip branduolys._versiju_progid) ---------- */
function autocadProgId(reg) {
  const versijos = new Set();
  for (const sakn of ["HKLM", "HKCU"]) {
    let t = "";
    try { t = reg(["query", `${sakn}\\SOFTWARE\\Autodesk\\AutoCAD`]); } catch { continue; }
    for (const m of t.matchAll(/\\AutoCAD\\R?(\d+)(?:\.(\d+))?\s*$/gim)) versijos.add(`${m[1]}.${m[2] || 0}`);
  }
  const sar = [];
  const skaiciai = v => v.split(".").map(Number);
  const tvarka = [...versijos].sort((a, b) => skaiciai(b)[0] - skaiciai(a)[0] || skaiciai(b)[1] - skaiciai(a)[1]);
  for (const v of tvarka) {
    const [maj, mn] = v.split(".");
    for (const vardas of (mn !== "0" ? [`AutoCAD.Application.${maj}.${mn}`] : []).concat([`AutoCAD.Application.${maj}`])) {
      try { reg(["query", `HKCR\\${vardas}`]); sar.push(vardas); } catch { /* neįdiegta */ }
    }
  }
  return sar;
}

/* ---------- AutoCAD kartais atmeta kvietimą, kai užimtas - kartojame (kaip branduolys.kartoti) ---------- */
async function kartoti(f, bandymu = 20, pauze = 500) {
  for (let i = 0; ; i++) {
    try { return f(); }
    catch (e) {
      const atmesta = /80010001|8001010a|rejected|atmet|busy|užimt/i.test(String(e && (e.message || e)));
      if (!atmesta || i >= bandymu - 1) throw e;
      await miegoti(pauze);
    }
  }
}

function masyvas(v) {
  if (v == null) return [];
  if (Array.isArray(v)) return v;
  if (typeof v.valueOf === "function" && Array.isArray(v.valueOf())) return v.valueOf();
  try { return Array.from(v); } catch { return [v]; }
}

/* ---------- 1. prisijungimas ---------- */
async function prisijungti(winax, progid, ats) {
  const klaidos = [];
  for (const vardas of ["AutoCAD.Application"].concat(progid.filter(v => v !== "AutoCAD.Application"))) {
    try {
      const t0 = Date.now();
      const acad = new winax.Object(vardas, { activate: true });
      const ver = await kartoti(() => String(acad.Version));
      // naujai paleistas per COM AutoCAD būna nematomas - taip sužinome, ar prisijungėme prie jau atidaryto
      let matomas = null, brez = null;
      try { matomas = !!acad.Visible; } catch { /* nieko */ }
      try { brez = Number(acad.Documents.Count); } catch { /* nieko */ }
      return { acad, vardas, ver, ms: Date.now() - t0, matomas, brez };
    } catch (e) { klaidos.push(`${vardas}: ${e.message || e}`); }
  }
  ats.rasyti("  Klaidos: " + klaidos.join(" | "));
  return null;
}

/* ---------- 2. objektų skaitymas ---------- */
async function skaityti(ms) {
  const n = await kartoti(() => Number(ms.Count));
  const t0 = Date.now(), tipai = {}, pavyzdziai = [];
  let perskaityta = 0;
  for (let i = 0; i < Math.min(n, 2000); i++) {
    let o, t;
    try { o = await kartoti(() => ms.Item(i)); t = String(o.ObjectName); } catch { continue; }
    tipai[t] = (tipai[t] || 0) + 1;
    if (!TIKRINAMI_TIPAI.has(t)) continue;
    perskaityta++;
    let aprasas;
    if (t === "AcDbLine") aprasas = { p: masyvas(o.StartPoint).slice(0, 2), q: masyvas(o.EndPoint).slice(0, 2) };
    else if (t === "AcDbCircle") aprasas = { c: masyvas(o.Center).slice(0, 2), r: Number(o.Radius) };
    else if (t === "AcDbArc") aprasas = { c: masyvas(o.Center).slice(0, 2), r: Number(o.Radius), a0: Number(o.StartAngle), a1: Number(o.EndAngle) };
    else aprasas = { virsunes: masyvas(o.Coordinates).length / 2, uzdara: !!o.Closed };
    aprasas.sluoksnis = String(o.Layer);
    if (pavyzdziai.length < 5) pavyzdziai.push(`${t} ${JSON.stringify(aprasas)}`);
  }
  return { n, perskaityta, tipai, pavyzdziai, ms: Date.now() - t0 };
}

/* ---------- 4. įvykiai: winax.getConnectionPoints(obj) -> [{getMethods, advise, unadvise}] ---------- */
function sukurtiSinka(metodai, irasyti) {
  const sinkas = {};
  for (const m of metodai) sinkas[m] = (...a) => irasyti(m, a);
  return sinkas;
}

function prisegtiIvykius(winax, obj, irasyti, ats, kas) {
  const slapukai = [];
  let tasku;
  try { tasku = masyvas(winax.getConnectionPoints(obj)); }
  catch (e) { ats.rasyti(`  ${kas}: getConnectionPoints klaida: ${e.message || e}`); return slapukai; }
  ats.rasyti(`  ${kas}: įvykių taškų ${tasku.length}`);
  tasku.forEach((cp, i) => {
    try {
      const metodai = masyvas(cp.getMethods()).map(String);
      const svarbus = metodai.filter(m => /Command|SysVar/i.test(m));
      ats.rasyti(`  ${kas}[${i}]: ${metodai.length} įvykiai, tarp jų ${svarbus.join(", ") || "-"}`);
      slapukai.push([cp, cp.advise(sukurtiSinka(metodai, irasyti))]);
    } catch (e) { ats.rasyti(`  ${kas}[${i}]: ${e.message || e}`); }
  });
  return slapukai;
}

function pumpuoti(winax) {
  try {
    if (typeof winax.peekAndDispatchMessages === "function") winax.peekAndDispatchMessages();
    else if (global.WScript && typeof global.WScript.Sleep === "function") global.WScript.Sleep(1);
  } catch { /* nieko */ }
}

async function laukti(sek, kasKarta) {
  const iki = Date.now() + sek * 1000;
  while (Date.now() < iki) {
    if (await kasKarta()) return true;
    await miegoti(50);
  }
  return false;
}

/* ---------- visas bandymas ---------- */
async function vykdyti({ winax, reg, spausdinti = console.log, lauktiKomandosS = LAUKTI_KOMANDOS_S, winaxVersija = "?" }) {
  const ats = naujaAtaskaita(spausdinti);
  ats.rasyti(`Brėžly JS ryšio bandymas  ${new Date().toISOString()}`);
  ats.rasyti(`Node ${process.version} ${process.arch}, winax ${winaxVersija}`);
  ats.rasyti("");

  const progid = (() => { try { return autocadProgId(reg); } catch { return []; } })();
  ats.rasyti(`Registre rastos AutoCAD versijos: ${progid.join(", ") || "nerasta"}`);
  const ry = await prisijungti(winax, progid, ats);
  ats.zingsnis(1, "Prisijungti prie AutoCAD", !!ry && ry.matomas !== false,
    ry ? `${ry.vardas}, versija ${ry.ver}, per ${ry.ms} ms, atidarytų brėžinių ${ry.brez}` +
      (ry.matomas === false ? " - PALEISTAS NAUJAS (nematomas) AutoCAD, o ne prisijungta prie atidaryto" : "")
      : "atidaryk AutoCAD ir paleisk iš naujo");
  if (!ry) return ats;
  const { acad } = ry;
  try { acad.Visible = true; } catch { /* nieko */ }

  // 2. skaitymas - dabartinis (tavo) brėžinys, tik skaitoma
  try {
    const doc = await kartoti(() => acad.ActiveDocument);
    const s = await skaityti(await kartoti(() => doc.ModelSpace));
    ats.zingsnis(2, "Perskaityti brėžinio objektus", true,
      `${String(doc.Name)}: objektų ${s.n}, tikrinamų ${s.perskaityta}, per ${s.ms} ms (${s.perskaityta ? (s.ms / s.perskaityta).toFixed(1) : "-"} ms/obj.)`);
    ats.rasyti("  Tipai: " + JSON.stringify(s.tipai));
    for (const p of s.pavyzdziai) ats.rasyti("  " + p);
  } catch (e) {
    ats.zingsnis(2, "Perskaityti brėžinio objektus", false, String(e.message || e));
  }

  // 3. braižymas - naujame brėžinyje
  let doc;
  try {
    doc = await kartoti(() => acad.Documents.Add());
    await kartoti(() => doc.Activate());
    const ms = await kartoti(() => doc.ModelSpace);
    const taskas = (x, y) => new winax.Variant([x, y, 0], "double");
    const l = await kartoti(() => ms.AddLine(taskas(0, 0), taskas(100, 50)));
    const c = await kartoti(() => ms.AddCircle(taskas(50, 25), 20));
    try { acad.ZoomExtents(); } catch { /* nieko */ }
    const p = masyvas(l.EndPoint);
    const gerai = Math.abs(p[0] - 100) < 1e-6 && Math.abs(p[1] - 50) < 1e-6 && Math.abs(Number(c.Radius) - 20) < 1e-6;
    ats.zingsnis(3, "Nubrėžti liniją ir apskritimą (naujame brėžinyje)", gerai, `${String(doc.Name)}, linijos galas ${JSON.stringify(p.slice(0, 2))}`);
  } catch (e) {
    ats.zingsnis(3, "Nubrėžti liniją ir apskritimą (naujame brėžinyje)", false, String(e.message || e));
  }
  if (!doc) { try { doc = acad.ActiveDocument; } catch { /* nieko */ } }

  // 4. komandos įvykiai
  const ivykiai = [], apklausa = [];
  const irasyti = (vardas, a) => ivykiai.push(`${vardas}(${a.map(x => String(x)).join(", ")})`);
  const slapukai = [...prisegtiIvykius(winax, doc, irasyti, ats, "Brėžinys"), ...prisegtiIvykius(winax, acad, irasyti, ats, "AutoCAD")];
  ats.rasyti("");
  ats.rasyti(`>>> Dabar AutoCAD'e (brėžinyje ${doc ? String(doc.Name) : "?"}) įvesk LINE, nubrėžk liniją ir spausk Esc. Laukiu ${lauktiKomandosS} s...`);
  let pries = "";
  const pagauta = await laukti(lauktiKomandosS, async () => {
    pumpuoti(winax);
    try {
      const dab = String(doc.GetVariable("CMDNAMES"));
      if (dab !== pries) { apklausa.push(dab || "(tuščia)"); pries = dab; }
    } catch { /* AutoCAD užimtas */ }
    const yraLine = s => /LINE/i.test(s);
    const evPradzia = ivykiai.some(e => /^Begin/i.test(e) && yraLine(e)), evPabaiga = ivykiai.some(e => /^End/i.test(e) && yraLine(e));
    return evPradzia && evPabaiga;
  });
  for (const [cp, sl] of slapukai) { try { cp.unadvise(sl); } catch { /* nieko */ } }
  const apklausaLine = apklausa.some(s => /LINE/i.test(s));
  ats.zingsnis(4, "Pagauti komandos pradžią ir pabaigą", pagauta || apklausaLine,
    pagauta ? "įvykiais (kaip Python versijoje)" : apklausaLine ? "tik apklausa CMDNAMES (atsarginis būdas veikia)" : "nepagauta nei įvykiais, nei apklausa");
  ats.rasyti("  Įvykiai: " + (ivykiai.slice(0, 30).join(" | ") || "nėra"));
  ats.rasyti("  CMDNAMES apklausa: " + (apklausa.slice(0, 30).join(" | ") || "nėra"));

  ats.rasyti("");
  const visi = [1, 2, 3, 4].every(n => ats.rez[n]);
  ats.rasyti(visi ? "VISKAS VEIKIA. Bandomąjį brėžinį gali uždaryti neišsaugojęs." : "Kai kas nepavyko - ataskaitą perskaitys Claude.");
  return ats;
}

/* ---------- imitacija (bandymui be Windows ir AutoCAD) ---------- */
function imitacija() {
  const objektas = (ObjectName, savybes) => ({ ObjectName, Layer: "0", ...savybes });
  const brezinys = vardas => {
    const daiktai = [objektas("AcDbLine", { StartPoint: [0, 0, 0], EndPoint: [10, 0, 0] }), objektas("AcDbCircle", { Center: [5, 5, 0], Radius: 2 }), objektas("AcDbText", {})];
    let sinkai = [];
    const ms = {
      get Count() { return daiktai.length; }, Item: i => daiktai[i],
      AddLine: (p, q) => { const o = objektas("AcDbLine", { StartPoint: p.valueOf(), EndPoint: q.valueOf() }); daiktai.push(o); return o; },
      AddCircle: (c, r) => { const o = objektas("AcDbCircle", { Center: c.valueOf(), Radius: r }); daiktai.push(o); return o; },
    };
    return {
      Name: vardas, ModelSpace: ms, Activate() {}, GetVariable: () => "",
      taskai: [{ getMethods: () => ["BeginCommand", "EndCommand", "SysVarChanged"],
        advise: sk => { sinkai.push(sk); setTimeout(() => { sk.BeginCommand("LINE"); sk.EndCommand("LINE"); }, 100); return sinkai.length; }, unadvise() {} }],
    };
  };
  const docs = [brezinys("Drawing1.dwg")];
  const acad = { Version: "25.1s (imitacija)", Visible: true, ZoomExtents() {}, get ActiveDocument() { return docs[docs.length - 1]; },
    Documents: { get Count() { return docs.length; }, Add: () => { const d = brezinys(`Drawing${docs.length + 1}.dwg`); docs.push(d); return d; } }, taskai: [] };
  const winax = {
    Object: function (vardas) { if (!/^AutoCAD\.Application/.test(vardas)) throw new Error("Invalid class string"); return acad; },
    Variant: function (v) { this.valueOf = () => v; },
    getConnectionPoints: o => o.taskai,
    peekAndDispatchMessages() {},
  };
  const reg = args => {
    if (/SOFTWARE\\Autodesk\\AutoCAD$/.test(args[1]) && args[1].startsWith("HKLM")) return "HKEY_LOCAL_MACHINE\\SOFTWARE\\Autodesk\\AutoCAD\\R25.1\n";
    if (args[1] === "HKCR\\AutoCAD.Application.25.1") return "ok";
    throw new Error("nerasta");
  };
  return { winax, reg };
}

async function main() {
  const imit = process.argv.includes("--imitacija");
  const aplankas = path.dirname(process.argv[1] || __filename);
  let winax, reg, ver = "?";
  if (imit) ({ winax, reg } = imitacija());
  else {
    try {
      winax = require("winax");
      try { ver = require("winax/package.json").version; } catch { /* nieko */ }
    } catch (e) {
      const t = `[NEPAVYKO] winax neįsikrovė: ${e.message || e}\r\n`;
      console.log(t); fs.writeFileSync(path.join(aplankas, "ataskaita.txt"), t, "utf8"); return 1;
    }
    reg = args => execFileSync("reg", args, { encoding: "utf8", windowsHide: true, stdio: ["ignore", "pipe", "ignore"] });
  }
  let ats;
  try {
    ats = await vykdyti({ winax, reg, winaxVersija: ver, lauktiKomandosS: imit ? 2 : LAUKTI_KOMANDOS_S });
  } catch (e) {
    ats = naujaAtaskaita(console.log); ats.rasyti("[KLAIDA] " + (e && e.stack || e));
  }
  const kelias = path.join(aplankas, "ataskaita.txt");
  fs.writeFileSync(kelias, "﻿" + ats.tekstas(), "utf8");
  console.log(`\nAtaskaita: ${kelias}`);
  return [1, 2, 3, 4].every(n => ats.rez[n]) ? 0 : 1;
}

module.exports = { vykdyti, imitacija, autocadProgId, sukurtiSinka, masyvas };

if (require.main === module) main().then(k => { process.exitCode = k; setTimeout(() => process.exit(k), 200); });
