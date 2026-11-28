// PLAN_JS.md 1 etapas: ryšio prototipas su imitacija (be Windows ir AutoCAD).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const P = require("../js/prototipas.js");

test("imitacijoje visi 4 žingsniai pavyksta", async () => {
  const { winax, reg } = P.imitacija();
  const ats = await P.vykdyti({ winax, reg, spausdinti: () => {}, lauktiKomandosS: 2 });
  assert.deepStrictEqual(ats.rez, { 1: true, 2: true, 3: true, 4: true });
  assert.match(ats.tekstas(), /BeginCommand\(LINE\)/);
});

test("be AutoCAD - 1 žingsnis nepavyksta, toliau nevykdoma", async () => {
  const winax = { Object: function () { throw new Error("Operation unavailable"); } };
  const ats = await P.vykdyti({ winax, reg: () => { throw new Error("nėra"); }, spausdinti: () => {} });
  assert.deepStrictEqual(ats.rez, { 1: false });
  assert.match(ats.tekstas(), /Operation unavailable/);
});

test("AutoCAD versijos iš registro - naujausios pirma", () => {
  const reg = a => {
    if (a[1] === "HKLM\\SOFTWARE\\Autodesk\\AutoCAD") return "HKEY_LOCAL_MACHINE\\SOFTWARE\\Autodesk\\AutoCAD\\R24.3\r\nHKEY_LOCAL_MACHINE\\SOFTWARE\\Autodesk\\AutoCAD\\R25.1\r\n";
    if (["HKCR\\AutoCAD.Application.25.1", "HKCR\\AutoCAD.Application.25", "HKCR\\AutoCAD.Application.24"].includes(a[1])) return "ok";
    throw new Error("nėra");
  };
  assert.deepStrictEqual(P.autocadProgId(reg), ["AutoCAD.Application.25.1", "AutoCAD.Application.25", "AutoCAD.Application.24"]);
});

test("įvykių sink'as - po funkciją kiekvienam įvykiui", () => {
  const g = [];
  const s = P.sukurtiSinka(["BeginCommand", "EndCommand"], (v, a) => g.push(v + ":" + a.join()));
  s.BeginCommand("LINE"); s.EndCommand("LINE");
  assert.deepStrictEqual(Object.keys(s), ["BeginCommand", "EndCommand"]);
  assert.deepStrictEqual(g, ["BeginCommand:LINE", "EndCommand:LINE"]);
});
