"use strict";
/* Dojo – Oberfläche. Kein Framework, kein Build: eine Datei, eigene SVG-Diagramme. */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const nf0 = new Intl.NumberFormat("de-DE", {maximumFractionDigits: 0});
const nf1 = new Intl.NumberFormat("de-DE", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const ohneTag = s => String(s ?? "").replace(/\s*\[[^\]]*\]/g, "").trim();
const nurText = s => String(s ?? "").replace(/<[^>]+>/g, "");
const ruhig = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const std = m => `${Math.floor(m / 60)}:${String(Math.round(m % 60)).padStart(2, "0")} h`;
const dauer = m => m == null ? "" : (m < 60 ? `${m} Min` : std(m));
const datum = iso => iso ? `${iso.slice(8, 10)}.${iso.slice(5, 7)}.` : "";
const S = {d: null, timer: null};
const GURT = {"Weiß": "#FFFFFF", "Gelb": "#F2C200", "Grün": "#2BB673", "Blau": "#1F5FBF", "Rot": "#E10600", "Schwarz": "#15161A"};

async function api(path, opt = {}) {
  const r = await fetch(path, {headers: {"Content-Type": "application/json"}, ...opt});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.fehler || r.statusText);
  return j;
}
function toast(msg, xp) {
  const t = $("#toast");
  t.innerHTML = esc(msg) + (xp ? `<span class="xp">+${xp} XP</span>` : "");
  t.classList.add("zeigen");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("zeigen"), 3200);
}
function konfetti() {
  if (ruhig()) return;
  const farben = ["#E10600", "#15161A", "#B8B9BE", "#F6F4F0"];
  for (let i = 0; i < 90; i++) {
    const k = document.createElement("i");
    k.className = "konfetti";
    k.style.left = Math.random() * 100 + "vw";
    k.style.background = farben[i % farben.length];
    k.style.animationDelay = Math.random() * .6 + "s";
    k.style.setProperty("--dx", (Math.random() * 200 - 100) + "px");
    document.body.appendChild(k);
    setTimeout(() => k.remove(), 2600);
  }
}
let beschaeftigt = false;
async function sag(text, still) {
  if (beschaeftigt) return {text: ""};          // Doppelklick schluckt den zweiten Auftrag
  beschaeftigt = true;
  $$("[data-say],[data-erl]").forEach(b => b.disabled = true);
  try {
    const r = await api("/api/sag", {method: "POST", body: JSON.stringify({text})});
    if (r.erledigt) fokusBeenden(r.erledigt);     // läuft gerade ein Block für diese Aufgabe, ist er vorbei
    if (r.xp) toast(nurText(r.text).slice(0, 140), r.xp); else if (!still) toast(nurText(r.text).slice(0, 140));
    if (r.konfetti) konfetti();
    await laden();
    if (r.erledigt) { const k = $(".schritt-karte"); if (k) { k.classList.remove("neu"); void k.offsetWidth; k.classList.add("neu"); } }
    return r;
  } finally {
    beschaeftigt = false;
    $$("[data-say],[data-erl]").forEach(b => b.disabled = false);
  }
}
const aufgabe = id => S.d.aufgaben.offen.find(a => a.id === id);

/* ---------- Laden und Zeichnen ---------- */
async function laden() {
  S.d = await api("/api/dashboard");
  $("#stand").textContent = "Stand " + S.d.stand.slice(11, 16);
  $$("[data-mentor]").forEach(x => x.textContent = S.d.mentor.name);
  $$("[data-rolle]").forEach(x => x.textContent = S.d.mentor.rolle);
  zeichnen();
}
function zeichnen() {
  const d = S.d, a = d.aufgaben, e = d.einstellungen, sp = d.spiel, c = d.commitments, sch = d.schaetzung, r = d.rituale;
  const h = new Date().getHours();
  const ritualKnopf = !r.aktiv ? "" : (!r.morgen && r.fragen.morgen.length && h < 15 ? `<button class="btn ghost gross" data-ritual="morgen">Morgenfragen</button>`
    : (!r.abend && r.fragen.abend.length && h >= 15 ? `<button class="btn ghost gross" data-ritual="abend">Abendfragen</button>` : ""));
  const eins = a.erste, eng1 = a.engpass_erste, min = parseInt(e.fokus_minuten || "25", 10);
  const offenDetails = Object.fromEntries($$("details[data-merk]").map(x => [x.dataset.merk, x.open]));
  const real = eins && eins.dauer && sch.belastbar && sch.faktor > 1.15 ? ` · realistisch ${dauer(Math.round(eins.dauer * sch.faktor))}` : "";
  $("#dojo").innerHTML = `
  <div class="grid g-hero">
    <div class="karte dunkel schritt-karte">
      <div class="kicker">Der eine Schritt${eins && eins.engpass ? ` <span class="eng-marke">am Engpass · ${nf0.format(sp.faktor)}× XP</span>` : ""}</div>
      <div class="eng">Engpass: ${d.engpass ? esc(ohneTag(d.engpass.text)) : "noch keiner benannt"}</div>
      <div id="schritt-inhalt">
        <div class="eins">${eins ? esc(ohneTag(eins.schritt || eins.aufgabe)) : "Schreib die erste Aufgabe auf."}</div>
        <div class="wozu">${eins ? `${esc(eins.id)} · ${esc(ohneTag(eins.aufgabe))}${eins.motiv ? " · wofür: " + esc(eins.motiv) : ""}${eins.dauer ? ` · geschätzt ${dauer(eins.dauer)}${real}` : " · <b>noch nicht geschätzt</b>"}${eins.schritt ? "" : ` · <b>erster Schritt fehlt</b>`}` : "Unten per Satz: „neu: …“"}</div>
      </div>
      <div class="knoepfe">
        <button class="btn rot gross" id="fokus-start" data-fokus="${eins ? esc(eins.id) : ""}">${min} Minuten anfangen</button>
        ${eins ? `<button class="btn ghost gross" data-erl="${esc(eins.id)}">Erledigt</button>` : ""}
        ${eng1 && (!eins || eng1.id !== eins.id) ? `<button class="btn ghost gross eng-knopf" data-fokus="${esc(eng1.id)}" title="${esc(ohneTag(eng1.aufgabe))}">Engpass-Block: ${esc(eng1.id)}</button>` : ""}
        ${ritualKnopf}
      </div>
      <div class="punkte" title="Fokusblöcke heute">${Array.from({length: Math.max(8, d.fokus_heute)}, (_, i) => `<i class="${i < d.fokus_heute ? "an" : ""}"></i>`).join("")}</div>
    </div>
    <div class="karte eng-karte">${engpassKarte(d.engpass_zeit, eng1)}</div>
  </div>

  <div class="inline-chat eingabe-zeile"><img src="/static/mentor.svg" alt="">
    <textarea id="satz" rows="1" placeholder="Sag es in einem Satz: „neu: …“ · „A2 tag di“ · „A2 dauer 45“ · „A2 engpass“ · „A2 erledigt 40“ · „geschafft BA 2“ · „zusage … bis Freitag“ · „sport“"></textarea>
    <button class="btn ghost mic" data-mic="satz" title="Diktieren">🎙</button><button class="btn rot" id="satz-senden">Senden</button></div>

  <div class="karte abschnitt">${wochenplan(d)}</div>

  <div class="grid g-2 abschnitt">
    <div class="karte"><div class="kicker">Liebig-Fass</div><h3>Die kürzeste Daube bestimmt den Wasserstand</h3>${fass(d.kennzahlen)}</div>
    <div class="karte"><div class="kicker">Monatsziele</div>${monatsziele(d.monatsziele)}</div>
  </div>

  <div class="karte abschnitt"><div class="kicker">Zeitband</div><h3>Dein Tag am Rechner</h3>${zeitband(d.tracking, e)}</div>

  <div class="grid g-3 abschnitt">
    <div class="karte"><div class="kicker">Zeit schätzen</div>${schaetzen(sch)}</div>
    <div class="karte"><div class="kicker">Wort-Quote</div><h3>Zugesagt und gehalten</h3>${zusagen(c)}</div>
    <div class="karte"><div class="kicker">Gürtel · Level ${sp.level} von ${sp.level_max}</div>
      <div class="guertel-name">${esc(sp.guertel)}${sp.streifen ? "" : "gurt"}</div>
      ${gurtSvg(sp.basis, sp.streifen)}
      <div class="balken"><i style="width:${sp.bis ? Math.min(100, (sp.xp - sp.von) / (sp.bis - sp.von) * 100) : 100}%"></i></div>
      <div class="unter"><b>${nf0.format(sp.xp)} XP</b>${sp.bis ? ` · noch ${nf0.format(sp.bis - sp.xp)} bis ${esc(sp.naechster)}` : ""}${r.aktiv ? ` · Serie ${r.serie} ${r.serie === 1 ? "Morgen" : "Morgen in Folge"}` : ""}</div>
      <div class="stufenreihe" title="Unterstufen dieses Gürtels">${sp.stufen.filter(s => s.gurt === sp.gurt_index).map(s => `<i title="${esc(s.name)} ab ${nf0.format(s.ab)} XP" style="background:${s.ab <= sp.xp ? (GURT[s.streifen || s.basis] || "#B8B9BE") : "transparent"}"></i>`).join("")}</div>
      <div class="unter" style="margin-top:10px">${sp.quellen.length ? sp.quellen.slice(0, 5).map(q => `${q.engpass ? "<b class='rot'>" : ""}${q.anzahl}× ${esc(q.art)} = ${q.xp}${q.engpass ? "</b>" : ""}`).join(" · ") : "Punkte gibt es nur für echte Handlungen."}</div>
      <div class="unter">Arbeit am Engpass zählt ${nf0.format(sp.faktor)}-fach.</div>
    </div>
  </div>

  <div class="karte abschnitt"><div class="kicker">Schieberegal</div><h3>${a.regal.length ? "Was Staub ansetzt" : "Nichts setzt Staub an"}</h3>${regal(a)}</div>

  <div class="karte abschnitt"><div class="kicker">Ideen</div>
    <details data-merk="ideen"><summary><h3>${d.ideen.length ? `${d.ideen.length} geparkt, nicht geplant` : "Keine Idee geparkt"}</h3></summary>
    ${d.ideen.length ? d.ideen.map(x => `<div class="aufg"><span class="id">${esc(x.id)}</span><div class="tx"><b>${esc(x.idee)}</b><small>seit ${datum(x.seit)}</small></div>
      <button class="btn ghost" data-say="${esc(x.id)} wird aufgabe">Wird Aufgabe</button><button class="btn ghost" data-say="${esc(x.id)} gestrichen">Streichen</button></div>`).join("") : `<p class="muted">Per Satz: „idee: …“. Freitags fliegt mindestens eine raus.</p>`}
    </details>
  </div>`;
  $$("details[data-merk]").forEach(x => { if (offenDetails[x.dataset.merk]) x.open = true; });
  binden();
  timerAnzeigen();
}

/* Am Engpass: die eine ehrliche Zahl, daneben die Zeit der Tätigkeit, in die man gern ausweicht */
function engpassKarte(z, eng1) {
  const max = Math.max(120, ...z.tage.map(t => Math.max(t.engpass_min, t.ausweich_min)));
  const W = 20, H = 70, heute = z.tage[z.tage.length - 1].tag;
  const anteil = Math.min(100, z.woche_min / (z.ziel_min || 1) * 100);
  return `<div class="kicker">Am Engpass</div>
    <div class="eng-zahl ${z.woche_min ? "" : "null"}">${std(z.woche_min)}</div>
    <div class="unter">diese Woche${z.gemessen ? `, gemessen am Rechner (${esc(z.zuordnung.join(", "))})` : ", aus Fokusblöcken an Engpass-Aufgaben"} · Ziel ${std(z.ziel_min)} · Vorwoche ${std(z.vorwoche_min)}</div>
    <div class="balken"><i style="width:${anteil}%"></i></div>
    <svg class="chart tage-bars" viewBox="0 0 ${z.tage.length * W} ${H + 18}" preserveAspectRatio="none">
      ${z.tage.map((t, i) => { const he = t.engpass_min / max * H, hb = t.ausweich_min / max * H;
        return `<g data-tip="<b>${t.wt} ${datum(t.tag)}</b><br>Am Engpass ${dauer(t.engpass_min) || "0 Min"}${z.ausweich_name ? `<br>${esc(z.ausweich_name)} ${dauer(t.ausweich_min) || "0 Min"}` : ""}${t.gemessen ? `<br>aktiv am Rechner ${dauer(t.aktiv_min)}` : "<br>ohne Tracking: Fokusblöcke"}">
          <rect x="${i * W}" y="0" width="${W}" height="${H + 18}" fill="${t.tag === heute ? "var(--rot-tint)" : "transparent"}"></rect>
          <rect x="${i * W + 3}" y="${H - hb}" width="6" height="${hb}" rx="2" fill="var(--hellgrau)"></rect>
          <rect x="${i * W + 10}" y="${H - Math.max(he, t.engpass_min ? 2 : 0)}" width="7" height="${Math.max(he, t.engpass_min ? 2 : 0)}" rx="2" fill="var(--rot)"></rect>
          <text x="${i * W + W / 2}" y="${H + 13}" text-anchor="middle">${t.wt[0]}</text></g>`; }).join("")}
      <line x1="0" x2="${z.tage.length * W}" y1="${H}" y2="${H}" stroke="var(--linie)"></line></svg>
    <div class="legende"><span><i style="background:#E10600"></i>am Engpass</span>${z.ausweich_name ? `<span><i style="background:#B8B9BE"></i>${esc(z.ausweich_name)}</span>` : ""}</div>
    <div class="unter eng-fazit">Heute <b>${dauer(z.heute_min) || "0 Min"}</b> am Engpass${z.ausweich_heute_min ? `, ${dauer(z.ausweich_heute_min)} ${esc(z.ausweich_name)}` : ""}.
      ${z.ausweich_woche_min > z.woche_min ? `Diese Woche <b class="rot">${std(z.ausweich_woche_min)} ${esc(z.ausweich_name)}</b> gegen ${std(z.woche_min)} am Engpass.` : ""}
      ${z.serie > 1 ? `Serie: <b>${z.serie} Tage</b> in Folge.` : ""}
      ${eng1 ? "" : `<br><b class="rot">Keine offene Engpass-Aufgabe.</b> Per Satz: „neu: …“, dann „A… engpass“.`}</div>`;
}

/* Wochenplan: heute bis Sonntag, je Tag geplante und realistische Zeit */
function wochenplan(d) {
  const w = d.woche, sch = d.schaetzung, a = d.aufgaben;
  const tage = w.tage.filter(t => !t.vorbei && (t.heute || t.ids.length || !["Sa", "So"].includes(t.wt)));
  const karte = id => { const x = aufgabe(id); if (!x) return "";
    return `<button class="wk-auf ${x.engpass ? "eng" : ""} ${x.ueberfaellig ? "alt" : ""}" data-auf="${esc(x.id)}">
      <span class="kopf"><b>${esc(x.id)}</b>${x.zeit ? `<span>${esc(x.zeit)}</span>` : ""}${x.dauer ? `<span>${dauer(x.dauer)}</span>` : `<span class="fehlt">ohne Schätzung</span>`}${x.engpass ? `<span class="e">Engpass</span>` : ""}</span>
      <span class="tt">${esc(ohneTag(x.aufgabe))}</span>${x.ueberfaellig ? `<span class="fehlt">geplant für ${datum(x.tag)}</span>` : ""}</button>`; };
  const zeile = id => { const x = aufgabe(id); if (!x) return "";
    return `<div class="aufg"><span class="id">${esc(x.id)}</span><div class="tx" data-auf="${esc(x.id)}" style="cursor:pointer"><b>${esc(ohneTag(x.aufgabe))}</b>
      <small>${x.tag ? datum(x.tag) + " · " : ""}${x.schritt ? "Erster Schritt: " + esc(x.schritt) : "erster Schritt fehlt"}${x.dauer ? " · " + dauer(x.dauer) : ""}${x.engpass ? " · <b class='rot'>Engpass</b>" : ""}${x.tage ? " · seit " + x.tage + " Tagen" : ""}</small></div>
      <button class="btn ghost" data-auf="${esc(x.id)}">Planen</button><button class="btn ghost" data-erl="${esc(x.id)}">Erledigt</button></div>`; };
  const gepl = tage.reduce((s, t) => s + t.geplant_min, 0), real = tage.reduce((s, t) => s + t.realistisch_min, 0);
  return `<div class="kicker">Wochenplan</div>
    <h3>${gepl ? `Noch ${std(gepl)} geplant${real !== gepl ? `, realistisch ${std(real)}` : ""}` : "Diese Woche ist noch nichts mit Dauer geplant"}</h3>
    <div class="wk" style="--n:${tage.length}">${tage.map(t => `<div class="wk-tag ${t.heute ? "heute" : ""}">
      <div class="wk-kopf"><b>${t.heute ? "Heute" : t.wt}</b> ${datum(t.tag)}
        <small>${t.geplant_min ? `${std(t.geplant_min)}${t.realistisch_min !== t.geplant_min ? ` → ${std(t.realistisch_min)}` : ""}` : (t.ids.length ? "ohne Zeiten" : "frei")}${t.ohne_dauer && t.geplant_min ? ` · ${t.ohne_dauer} ohne Schätzung` : ""}</small>
        ${t.ids.length && !t.engpass_geplant ? `<small class="warn">kein Engpass-Block</small>` : ""}</div>
      ${t.ids.map(karte).join("") || `<p class="muted leer">nichts geplant</p>`}</div>`).join("")}</div>
    ${sch.belastbar && sch.faktor > 1.15 ? `<div class="unter" style="margin-top:10px">Der Pfeil rechnet mit deinem Schätzfaktor ${nf1.format(sch.faktor)}.</div>` : ""}
    <details data-merk="ohne" class="wk-rest"><summary>Ohne Tag <b>${w.ohne_tag.length}</b></summary>${w.ohne_tag.map(zeile).join("") || `<p class="muted">Alles hat einen Tag.</p>`}</details>
    ${w.spaeter.length ? `<details data-merk="spaeter" class="wk-rest"><summary>Später <b>${w.spaeter.length}</b></summary>${w.spaeter.map(zeile).join("")}</details>` : ""}
    ${a.offen.length ? "" : `<p class="muted">Leer. Per Satz: „neu: …“</p>`}`;
}

function gurtSvg(basis, streifen) {
  const f = GURT[basis] || "#fff", s = streifen ? (GURT[streifen] || "#B8B9BE") : null;
  return `<svg viewBox="0 0 300 60" class="chart" style="margin:8px 0 6px" aria-hidden="true">
    <rect x="4" y="20" width="292" height="20" rx="4" fill="${f}" stroke="#15161A" stroke-width="2"></rect>
    ${s ? `<rect x="252" y="20" width="14" height="20" fill="${s}" stroke="#15161A" stroke-width="2"></rect>` : ""}
    <path d="M132 14 h36 v32 h-36 z" fill="${f}" stroke="#15161A" stroke-width="2"></path>
    <path d="M140 46 l-14 12 M160 46 l14 12" stroke="#15161A" stroke-width="6" stroke-linecap="round"></path>
    <path d="M140 46 l-14 12 M160 46 l14 12" stroke="${f}" stroke-width="3" stroke-linecap="round"></path></svg>`;
}

function fass(k) {
  const bek = k.filter(x => x.wert != null && x.ziel);
  const roh = x => Math.max(0, Math.min(1, x.wert / x.ziel));
  const anteil = x => Math.max(0.03, roh(x));
  const tief = bek.length ? bek.reduce((m, x) => roh(x) < roh(m) ? x : m) : null;
  const B = 84, L = 20, H = 150, W = L * 2 + k.length * B;
  const stand = tief ? roh(tief) : 0;
  const fmt = x => x.wert == null ? "?" : (x.einheit === "%" ? nf0.format(x.wert) + " %" : (x.einheit === "h" ? nf1.format(x.wert) + " h" : nf0.format(x.wert)));
  const zielFmt = x => x.einheit === "h" ? nf1.format(x.ziel) : nf0.format(x.ziel);
  return `<svg class="chart fass" viewBox="0 0 ${W} ${H + 76}">
    <rect class="wasser" x="${L}" y="${H - stand * H + 10}" width="${k.length * B}" height="${stand * H}" fill="var(--rot-tint)"></rect>
    ${k.map((x, i) => { const a = x.wert == null ? 0.03 : anteil(x), rot = tief && x.name === tief.name;
      return `<g data-tip="<b>${esc(x.name)}</b><br>${esc(fmt(x))} von ${zielFmt(x)} ${esc(x.einheit)}<br>Quelle: ${esc(x.quelle)}">
      <rect x="${L + i * B + 3}" y="10" width="${B - 6}" height="${H}" rx="5" fill="none" stroke="var(--linie)" stroke-dasharray="3 4"></rect>
      <rect class="bar" style="animation-delay:${i * .08}s" x="${L + i * B + 3}" y="${H - a * H + 10}" width="${B - 6}" height="${a * H}" rx="5" fill="${rot ? "var(--rot)" : "var(--schwarz)"}" ${x.wert == null ? 'opacity=".25"' : ""}></rect>
      <text class="zahl" x="${L + i * B + B / 2}" y="${H + 30}" text-anchor="middle" ${rot ? 'style="fill:var(--rot)"' : ""}>${esc(fmt(x))}</text>
      <text x="${L + i * B + B / 2}" y="${H + 45}" text-anchor="middle">von ${zielFmt(x)}${x.einheit === "%" ? " %" : x.einheit === "h" ? " h" : ""}</text>
      <text class="name" x="${L + i * B + B / 2}" y="${H + 62}" text-anchor="middle">${esc(x.name)}</text></g>`; }).join("")}
    <rect x="${L - 6}" y="${H + 6}" width="${k.length * B + 12}" height="6" rx="3" fill="var(--schwarz)"></rect></svg>
    <div class="unter">${tief ? `Kürzeste Daube: <b>${esc(tief.name)}</b> mit ${Math.round(roh(tief) * 100)} % vom Ziel (${esc(tief.quelle)}).` : "Noch keine Zahlen."}
    ${k.some(x => x.wert == null) ? " Blasse Dauben haben noch kein Ziel oder keine Daten." : ""}</div>`;
}

function monatsziele(l) {
  if (!l.monat) return `<h3>Keine Monatsziele</h3><div class="hinweisbox"><b>Für diesen Monat steht nichts Zählbares.</b> Trag in <i>Monatsziele.md</i> je Ziel eine Zeile mit Soll ein. Ohne Soll kann ich nicht sagen, ob du vorankommst.</div>`;
  const frist = l.rest_tage > 0 ? `noch ${l.rest_tage} ${l.rest_tage === 1 ? "Tag" : "Tage"}` : "heute ist der letzte Tag";
  return `<h3>${esc(l.monat_name)}: ${l.geschafft} von ${l.soll}</h3>
    <div class="unter"><b>${frist}</b> · abhaken per Satz: „geschafft ${esc((l.zeilen[0] || {}).kuerzel || "BA")} 2“</div>
    <div style="display:grid;gap:12px;margin-top:12px">${l.zeilen.map(x => `<div>
      <div style="display:flex;justify-content:space-between;font-size:13px"><span><b>${esc(x.ziel)}</b> <span class="muted">${esc(x.kuerzel)}</span></span>
        <b>${x.soll == null ? `<span class="rot">Soll fehlt</span>` : `${x.geschafft} von ${x.soll}`}</b></div>
      <div class="balken ${x.soll && x.geschafft >= x.soll ? "schwarz" : ""}"><i style="width:${x.soll ? Math.min(100, x.geschafft / x.soll * 100) : 0}%"></i></div>
      ${x.was ? `<div class="unter">${esc(x.was)}</div>` : ""}</div>`).join("")}</div>`;
}

function schaetzen(s) {
  if (!s.anzahl) return `<h3>Noch keine Messung</h3><p class="unter">Gib jeder Aufgabe vorher eine Dauer („A2 dauer 45“) und sag beim Abhaken, wie lange es wirklich war. Ab drei Aufgaben rechne ich dir aus, um wie viel du dich verschätzt.</p>`;
  const max = Math.max(...s.liste.map(x => Math.max(x.dauer, x.ist)));
  return `<h3>${s.faktor > 1.15 ? `Du brauchst ${nf1.format(s.faktor)}× so lange wie geschätzt` : s.faktor < 0.85 ? `Du bist schneller als geschätzt (${nf1.format(s.faktor)}×)` : "Du schätzt gut"}</h3>
    <div class="unter">${s.anzahl} ${s.anzahl === 1 ? "Aufgabe" : "Aufgaben"}: geschätzt ${std(s.geschaetzt_min)}, gebraucht ${std(s.gebraucht_min)}${s.belastbar ? "" : " · ab drei Messungen rechne ich damit"}</div>
    <div class="schaetz">${s.liste.map(x => `<div title="${esc(ohneTag(x.aufgabe))}"><span>${esc(x.id)}</span>
      <svg class="chart" viewBox="0 0 100 12" preserveAspectRatio="none"><rect y="0" width="${x.dauer / max * 100}" height="5" rx="2" fill="var(--hellgrau)"></rect><rect y="7" width="${x.ist / max * 100}" height="5" rx="2" fill="${x.ist > x.dauer * 1.25 ? "var(--rot)" : "var(--schwarz)"}"></rect></svg>
      <small>${x.dauer} → ${x.ist}</small></div>`).join("")}</div>
    <div class="legende"><span><i style="background:#B8B9BE"></i>geschätzt</span><span><i style="background:#15161A"></i>gebraucht</span></div>`;
}

function zusagen(c) {
  const q = c.quote, u = 2 * Math.PI * 34;
  return `<div class="ring-wrap"><svg viewBox="0 0 84 84" width="96" height="96"><circle cx="42" cy="42" r="34" fill="none" stroke="var(--linie)" stroke-width="9"></circle>
    <circle cx="42" cy="42" r="34" fill="none" stroke="var(--rot)" stroke-width="9" stroke-linecap="round" transform="rotate(-90 42 42)" stroke-dasharray="${u}" stroke-dashoffset="${u * (1 - (q ?? 0) / 100)}" style="transition:stroke-dashoffset 1s"></circle>
    <text x="42" y="49" text-anchor="middle" style="font-family:var(--anton);font-size:20px">${q == null ? "–" : q + " %"}</text></svg>
    <div><b>${c.gehalten}</b> gehalten · <b>${c.gebrochen}</b> gebrochen · <b>${c.offen.length}</b> offen
      <div class="unter">Buddy: ${esc(ohneTag(c.buddy.Wer || "noch niemand"))}</div></div></div>
    ${c.offen.map(x => `<div class="aufg"><span class="id">${esc(x.id)}</span><div class="tx"><b>${esc(x.zusage)}</b><small>bis ${datum(x.bis)}${x.rest_tage != null ? (x.rest_tage < 0 ? ` · <span class="minus">${-x.rest_tage} Tage drüber</span>` : ` · noch ${x.rest_tage} Tage`) : ""}</small></div>
      <button class="btn ghost" data-say="${esc(x.id)} gehalten">Gehalten</button><button class="btn ghost" data-say="${esc(x.id)} gebrochen">Gebrochen</button></div>`).join("") || `<p class="muted" style="margin-top:12px">Keine offene Zusage. Per Satz: „zusage … bis Freitag“.</p>`}
    <button class="btn ghost" id="bericht" style="margin-top:12px">Wochenbericht für den Buddy kopieren</button>`;
}

function zeitband(t, e) {
  if (!t.aktiv) return `<div class="hinweisbox"><b>Tracking läuft nicht (freiwillig).</b> Mit <a href="https://activitywatch.net" target="_blank" rel="noopener">ActivityWatch</a> auf deinem Rechner erscheint hier dein Tag: jede App, jede Minute, und wie viel davon am Engpass war. Ohne Tracking rechnet das Dojo mit deinen Fokusblöcken. Die Zuordnung steht in <i>Regeln.md</i>.</div>`;
  const soll = (e.soll_start || "09:30").split(":"), sollMin = (+soll[0]) * 60 + (+soll[1]);
  const eng = (e.engpass_zuordnung || "").split(",").map(x => x.trim().toLowerCase());
  const farbe = s => eng.includes(s.z.toLowerCase()) ? "#E10600" : s.z === "Ablenkung" ? "#B8B9BE" : s.z === "Unklar" ? "#DEDCD8" : "#15161A";
  const engMin = t.summen.filter(x => eng.includes(x.z.toLowerCase())).reduce((a, x) => a + x.min, 0), ges = t.aktiv_stunden * 60 || 1;
  return `<svg class="band" viewBox="0 0 1440 110" preserveAspectRatio="none">
    <rect x="0" y="20" width="1440" height="50" rx="6" fill="var(--papier)" stroke="var(--linie)"></rect>
    ${t.segmente.map(s => `<rect x="${s.s}" y="20" width="${Math.max(1, s.d)}" height="50" fill="${farbe(s)}" data-tip="<b>${esc(s.z)}</b><br>${zeit(s.s)}–${zeit(s.s + s.d)} · ${Math.round(s.d)} Min"></rect>`).join("")}
    <line x1="${sollMin}" x2="${sollMin}" y1="10" y2="80" stroke="var(--rot)" stroke-width="3" stroke-dasharray="6 5"></line>
    ${[0, 3, 6, 9, 12, 15, 18, 21].map(h => `<text x="${h * 60 + 4}" y="100">${h}</text>`).join("")}</svg>
    <div class="legende"><span><i style="background:#E10600"></i>am Engpass ${Math.round(engMin / ges * 100)} %</span><span><i style="background:#15161A"></i>anderes</span><span><i style="background:#B8B9BE"></i>Ablenkung</span><span><i style="background:#DEDCD8"></i>unklar</span>
      <span>Start <b>${esc(t.erster || "–")}</b> (Soll ${esc(e.soll_start || "09:30")})</span><span>aktiv <b>${nf1.format(t.aktiv_stunden)} h</b></span></div>
    <div class="unter" style="margin-top:8px">${t.summen.filter(x => x.min).slice(0, 6).map(x => `${esc(x.z)} ${Math.floor(x.min / 60)}:${String(x.min % 60).padStart(2, "0")}`).join(" · ")}
      ${t.unklar && t.unklar.length ? `<br>Noch nicht zugeordnet: ${t.unklar.map(x => `${esc(x.app)} (${x.min} Min)`).join(", ")}` : ""}</div>`;
}
const zeit = m => `${String(Math.floor(m / 60) % 24).padStart(2, "0")}:${String(Math.floor(m % 60)).padStart(2, "0")}`;

function regal(a) {
  if (!a.regal.length) return `<p class="muted">Keine Aufgabe liegt länger als die Schwelle. So soll es bleiben.</p>`;
  return `<div class="regal">${[...a.regal].sort((x, y) => (y.engpass - x.engpass) || (y.tage - x.tage)).map(x => `<div class="kiste ${x.engpass ? "eng" : ""}" data-auf="${esc(x.id)}" title="Klick: planen">
    <div class="staub" style="height:${Math.min(100, Math.floor(x.tage / 7) * 9)}%"></div>
    <span class="tage">${x.tage} Tage</span>${x.engpass ? `<span class="e">Engpass</span>` : ""}<b>${esc(ohneTag(x.aufgabe))}</b>
    <span class="mini">${x.schritt ? "Erster Schritt: " + esc(x.schritt) : "Noch kein erster Schritt"}</span></div>`).join("")}</div>`;
}

/* ---------- Bedienung ---------- */
let tipEl;
function binden() {
  $$("[data-say]").forEach(b => b.onclick = () => sag(b.dataset.say).catch(e => toast(e.message)));
  $$("[data-erl]").forEach(b => b.onclick = ev => { ev.stopPropagation(); erledigen(b.dataset.erl); });
  $$("[data-auf]").forEach(b => b.onclick = () => aufgabeDialog(b.dataset.auf));
  $$("[data-fokus]").forEach(b => b.onclick = () => fokusStarten(b.dataset.fokus));
  $$("[data-ritual]").forEach(b => b.onclick = () => ritual(b.dataset.ritual));
  const senden = () => { const f = $("#satz"), v = f.value.trim(); if (!v) return; f.value = ""; sag(v).then(r => { blase(esc(r.text)); if (r.neu) aufgabeDialog(r.neu); }).catch(e => toast(e.message)); };
  $("#satz-senden").onclick = senden;
  $("#satz").addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); senden(); } });
  const b = $("#bericht");
  if (b) b.onclick = async () => {
    try { const r = await api("/api/bericht"); await navigator.clipboard.writeText(r.text); toast("Wochenbericht kopiert. Schick ihn an deinen Buddy."); }
    catch (e) { toast("Kopieren ging nicht: " + e.message); }
  };
  if (!tipEl) { tipEl = document.createElement("div"); tipEl.className = "tip"; document.body.appendChild(tipEl); }
  $$("[data-tip]").forEach(el => {
    el.onmousemove = e => { tipEl.innerHTML = el.dataset.tip; tipEl.style.opacity = 1; tipEl.style.left = Math.min(e.clientX + 14, innerWidth - 270) + "px"; tipEl.style.top = (e.clientY + 14) + "px"; };
    el.onmouseleave = () => tipEl.style.opacity = 0;
  });
  bindMics();
}

/* Dialog im Vollbild: eine Sache, sonst nichts */
function dialog(html) {
  const el = $("#ritual");
  el.innerHTML = `<div class="innen">${html}</div>`;
  el.classList.add("offen");
  $$("[data-zu]", el).forEach(b => b.onclick = dialogZu);
  $$(".wahl button", el).forEach(b => b.onclick = () => { const f = $("#" + b.parentElement.dataset.fuer); f.value = b.dataset.v; $$("button", b.parentElement).forEach(x => x.classList.toggle("an", x === b)); });
  return el;
}
function dialogZu() { $("#ritual").classList.remove("offen"); }
document.addEventListener("keydown", e => { if (e.key === "Escape") dialogZu(); });

/* Ritual: eine Frage nach der anderen, sonst nichts */
function ritual(wann) {
  const fragen = S.d.rituale.fragen[wann] || [], antworten = []; let i = 0;
  if (!fragen.length) return;
  const zeigen = () => {
    dialog(`<div class="kicker">${wann === "morgen" ? "Morgen" : "Abend"} · Frage ${i + 1} von ${fragen.length}</div>
      <div class="frage">${esc(fragen[i])}</div><textarea id="r-text" placeholder="Sprich oder schreib. Ein Satz reicht."></textarea>
      <div class="zeile unten"><button class="btn ghost mic" data-mic="r-text">🎙 Diktieren</button><span style="flex:1"></span>
        <button class="btn ghost" data-zu>Abbrechen</button><button class="btn rot gross" id="r-weiter">${i + 1 < fragen.length ? "Weiter" : "Fertig"}</button></div>`);
    bindMics(); setTimeout(() => $("#r-text").focus(), 80);
    $("#r-weiter").onclick = async () => {
      antworten.push($("#r-text").value.trim() || "–"); i++;
      if (i < fragen.length) return zeigen();
      dialogZu();
      try { await sag(`${wann}: ` + antworten.map((a, k) => `(${k + 1}) ${a}`).join(" ")); } catch (e) { toast(e.message); }
    };
  };
  zeigen();
}

const DAUERN = [15, 25, 45, 60, 90, 120, 180];
function aufgabeDialog(id) {
  const x = aufgabe(id); if (!x) return;
  const heute = S.d.heute, tage = S.d.woche.tage.filter(t => !t.vorbei);
  const el = dialog(`<div class="kicker">${esc(x.id)} planen${x.tage ? ` · liegt seit ${x.tage} Tagen` : ""}</div>
    <div class="frage klein">${esc(ohneTag(x.aufgabe))}</div>
    <label>Wann?</label>
    <div class="wahl" data-fuer="d-tag">${tage.map(t => `<button data-v="${t.tag}" class="${x.tag === t.tag ? "an" : ""}">${t.tag === heute ? "Heute" : t.wt}</button>`).join("")}<button data-v="" class="${x.tag ? "" : "an"}">kein Tag</button></div>
    <div class="zeile"><input type="date" id="d-tag" value="${esc(x.tag)}"><input type="time" id="d-zeit" value="${esc(x.zeit)}" title="Uhrzeit, freiwillig"></div>
    <label>Wie lange schätzt du? Erst schätzen, dann anfangen.</label>
    <div class="wahl" data-fuer="d-dauer">${DAUERN.map(m => `<button data-v="${m}" class="${x.dauer === m ? "an" : ""}">${dauer(m)}</button>`).join("")}</div>
    <div class="zeile"><input type="number" id="d-dauer" min="0" step="5" value="${x.dauer ?? ""}" placeholder="Minuten"><span class="muted">Minuten${S.d.schaetzung.belastbar && S.d.schaetzung.faktor > 1.15 ? ` · dein Faktor bisher: ${nf1.format(S.d.schaetzung.faktor)}×` : ""}</span></div>
    <label>Erster Schritt (unter 25 Minuten)</label>
    <input type="text" id="d-schritt" value="${esc(x.schritt)}" placeholder="z. B. Ordner öffnen, drei Clips markieren">
    <label class="haken"><input type="checkbox" id="d-eng" ${x.engpass ? "checked" : ""}> Arbeit am Engpass (${esc(S.d.engpass ? ohneTag(S.d.engpass.text) : "–")}) · ${nf0.format(S.d.spiel.faktor)}× XP</label>
    <div class="zeile unten"><button class="btn ghost" data-zu>Schließen</button><button class="btn ghost" id="d-oben">Ganz nach oben</button><span style="flex:1"></span>
      <button class="btn ghost" id="d-erl">Erledigt</button><button class="btn rot gross" id="d-ok">Speichern</button></div>`);
  $("#d-tag").oninput = () => $$('[data-fuer="d-tag"] button', el).forEach(b => b.classList.toggle("an", b.dataset.v === $("#d-tag").value));
  const speichern = async () => {
    await api("/api/aufgabe", {method: "POST", body: JSON.stringify({id: x.id, felder: {tag: $("#d-tag").value, zeit: $("#d-zeit").value,
      dauer: $("#d-dauer").value, schritt: $("#d-schritt").value, engpass: $("#d-eng").checked}})});
  };
  $("#d-ok").onclick = async () => { try { await speichern(); dialogZu(); await laden(); toast(`${x.id} geplant.`); } catch (e) { toast(e.message); } };
  $("#d-oben").onclick = async () => { try { await speichern(); dialogZu(); await sag(`${x.id} nach oben`); } catch (e) { toast(e.message); } };
  $("#d-erl").onclick = async () => { try { await speichern(); await laden(); dialogZu(); erledigen(x.id); } catch (e) { toast(e.message); } };
}

/* Abhaken mit Rückblick: geschätzt gegen gebraucht. Das trainiert das Schätzen. */
function erledigen(id) {
  const x = aufgabe(id); if (!x) return;
  const min = parseInt(S.d.einstellungen.fokus_minuten || "25", 10), bl = (S.d.bloecke || {})[x.id] || 0, gemessen = bl * min;
  if (!x.dauer && !bl) return sag(`${x.id} erledigt`).catch(e => toast(e.message));
  const vor = gemessen || x.dauer;
  dialog(`<div class="kicker">${esc(x.id)} erledigt</div>
    <div class="frage">Wie lange hat es wirklich gedauert?</div>
    <p class="muted">${esc(ohneTag(x.aufgabe))}<br>${x.dauer ? `Geschätzt hattest du <b>${dauer(x.dauer)}</b>.` : "Du hattest nicht geschätzt."} ${bl ? `Die Uhr lief ${bl} ${bl === 1 ? "Block" : "Blöcke"} = <b>${dauer(gemessen)}</b>.` : "Die Uhr lief nicht mit."}</p>
    <div class="wahl" data-fuer="e-ist">${[...new Set([x.dauer, gemessen, ...DAUERN].filter(Boolean))].sort((a, b) => a - b).slice(0, 9).map(m => `<button data-v="${m}" class="${m === vor ? "an" : ""}">${dauer(m)}</button>`).join("")}</div>
    <div class="zeile"><input type="number" id="e-ist" min="0" step="5" value="${vor}"><span class="muted">Minuten</span></div>
    <div class="zeile unten"><button class="btn ghost" data-zu>Abbrechen</button><span style="flex:1"></span>
      <button class="btn ghost" id="e-ohne">Ohne Zeit abhaken</button><button class="btn rot gross" id="e-ok">Erledigt</button></div>`);
  $("#e-ok").onclick = () => { const v = parseInt($("#e-ist").value, 10); dialogZu(); sag(v > 0 ? `${x.id} erledigt ${v}` : `${x.id} erledigt`).then(r => blase(esc(r.text))).catch(e => toast(e.message)); };
  $("#e-ohne").onclick = () => { dialogZu(); sag(`${x.id} erledigt`).catch(e => toast(e.message)); };
}

/* Fokusblock: Endzeit liegt im Browser, übersteht Neuladen. Vor dem ersten Block wird geschätzt. */
function fokusStarten(id) {
  const x = id ? aufgabe(id) : null;
  if (x && !x.dauer) {
    dialog(`<div class="kicker">${esc(x.id)} · bevor du anfängst</div>
      <div class="frage">Wie lange brauchst du für die ganze Aufgabe?</div>
      <p class="muted">${esc(ohneTag(x.aufgabe))}<br>Schätz jetzt. Beim Abhaken siehst du, wie nah du dran warst.</p>
      <div class="wahl gross" data-fuer="f-dauer">${DAUERN.map(m => `<button data-v="${m}">${dauer(m)}</button>`).join("")}</div>
      <input type="hidden" id="f-dauer" value="">
      <div class="zeile unten"><button class="btn ghost" data-zu>Abbrechen</button><span style="flex:1"></span>
        <button class="btn ghost" id="f-ohne">Ohne Schätzung starten</button><button class="btn rot gross" id="f-ok">Uhr starten</button></div>`);
    $("#f-ohne").onclick = () => { dialogZu(); timerStart(x); };
    $("#f-ok").onclick = async () => {
      const v = $("#f-dauer").value;
      try { if (v) { await api("/api/aufgabe", {method: "POST", body: JSON.stringify({id: x.id, felder: {dauer: v}})}); await laden(); } }
      catch (e) { toast(e.message); }
      dialogZu(); timerStart(aufgabe(x.id) || x);
    };
    return;
  }
  timerStart(x);
}
function timerStart(x) {
  const min = parseInt(S.d.einstellungen.fokus_minuten || "25", 10);
  try { localStorage.setItem("dojo-fokus", JSON.stringify({ende: Date.now() + min * 60000, id: x ? x.id : null, eng: !!(x && x.engpass),
    was: x ? x.id + " " + ohneTag(x.schritt || x.aufgabe) : "frei"})); } catch (e) {}
  timerAnzeigen();
  scrollTo({top: 0, behavior: "smooth"});
}
function fokusBeenden(id) {
  let f = null; try { f = JSON.parse(localStorage.getItem("dojo-fokus") || "null"); } catch (e) {}
  if (f && (!id || f.id === id || (f.was || "").startsWith(id + " "))) {
    try { localStorage.removeItem("dojo-fokus"); } catch (e) {}
    clearInterval(S.timer); document.title = "Dojo";
  }
}
function timerAnzeigen() {
  clearInterval(S.timer);
  let f = null; try { f = JSON.parse(localStorage.getItem("dojo-fokus") || "null"); } catch (e) {}
  if (!f) { document.title = "Dojo"; return; }
  // Die Uhr gehört zu einer Aufgabe. Ist diese nicht mehr offen, endet der Block.
  const fid = f.id || (f.was || "").split(" ")[0];
  if (fid && fid !== "frei" && S.d && !aufgabe(fid)) { fokusBeenden(); return; }
  const box = $("#schritt-inhalt"), knopf = $("#fokus-start");
  box.innerHTML = `<div class="uhr laeuft" id="uhr"></div><div class="wozu">${esc(f.was)} · nur das, sonst nichts. Handy aus dem Raum.${f.eng ? " <b>Arbeit am Engpass.</b>" : ""}</div>`;
  knopf.textContent = "Abbrechen"; knopf.className = "btn ghost gross";
  knopf.onclick = () => { try { localStorage.removeItem("dojo-fokus"); } catch (e) {} zeichnen(); };
  $$(".eng-knopf").forEach(b => b.remove());
  const tick = () => {
    // Ein anderer Tab hat den Block schon beendet oder abgebrochen: hier nichts mehr melden.
    let jetzt = null; try { jetzt = JSON.parse(localStorage.getItem("dojo-fokus") || "null"); } catch (e) {}
    if (!jetzt || jetzt.ende !== f.ende) { clearInterval(S.timer); document.title = "Dojo"; laden().catch(() => {}); return; }
    const rest = Math.round((f.ende - Date.now()) / 1000);
    if (rest <= 0) {
      clearInterval(S.timer); try { localStorage.removeItem("dojo-fokus"); } catch (e) {}
      document.title = "Fertig · Dojo";
      sag("fokus " + f.was, true).then(r => { if (r.art === "schon") return; konfetti(); blase(esc(r.text || "Ein Block.") + " Oder erst fünf Minuten ans Fenster?"); });
      return;
    }
    const t = `${String(Math.floor(rest / 60)).padStart(2, "0")}:${String(rest % 60).padStart(2, "0")}`;
    const u = $("#uhr"); if (u) u.textContent = t; document.title = t + " · Fokus";
  };
  tick(); S.timer = setInterval(tick, 1000);
}

/* Sprechblase und Chat */
function blase(html) {
  const b = $("#bubble");
  b.innerHTML = html + `<span class="tipp">Klick auf mich, wenn du etwas festhalten willst.</span>`;
  b.classList.add("zeigen"); clearTimeout(b._h); b._h = setTimeout(() => b.classList.remove("zeigen"), 14000);
}
function nachricht(wer, text) {
  const el = document.createElement("div"); el.className = "msg " + wer; el.textContent = text;
  $("#chat-verlauf").appendChild(el); el.scrollIntoView({behavior: "smooth", block: "end"}); return el;
}
function chatAuf() {
  $("#bubble").classList.remove("zeigen"); $("#chat").classList.add("offen"); $("#chat").setAttribute("aria-hidden", "false");
  if (!$("#chat-verlauf").children.length && S.d) S.d.interventionen.forEach(i => nachricht("mentor", nurText(i.text)));
  setTimeout(() => $("#chat-text").focus(), 200);
}
async function chatSenden(text) {
  text = text.trim(); if (!text) return;
  nachricht("ich", text); $("#chat-text").value = "";
  try { const r = await sag(text, true); nachricht("mentor", r.text); if (r.xp) toast("Notiert", r.xp); }
  catch (e) { nachricht("mentor", "Das hat nicht geklappt: " + e.message); }
}
$("#avatar").onclick = chatAuf; $("#bubble").onclick = chatAuf;
$("#chat-zu").onclick = () => { $("#chat").classList.remove("offen"); $("#chat").setAttribute("aria-hidden", "true"); };
$("#chat-form").onsubmit = e => { e.preventDefault(); chatSenden($("#chat-text").value); };
$("#chat-text").addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); chatSenden($("#chat-text").value); } });
$$("#chat-chips button").forEach(b => b.onclick = () => chatSenden(b.dataset.say));

function bindMics() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  $$(".mic").forEach(btn => {
    if (btn._ok) return; btn._ok = true;
    const feld = () => btn.dataset.mic ? $("#" + btn.dataset.mic) : $("#chat-text");
    btn.onclick = () => {
      if (!SR) { toast("Diktieren geht hier nicht. Nimm das macOS-Diktat (2× Fn)."); feld().focus(); return; }
      if (btn._rec) { btn._rec.stop(); return; }
      const rec = new SR(); rec.lang = "de-DE"; rec.interimResults = true; rec.continuous = true;
      const start = feld().value;
      rec.onresult = e => { feld().value = (start ? start + " " : "") + [...e.results].map(x => x[0].transcript).join(" "); };
      rec.onend = () => { btn.classList.remove("aktiv"); btn._rec = null; };
      rec.onerror = () => toast("Diktieren abgebrochen. Alternativ macOS-Diktat (2× Fn).");
      btn._rec = rec; btn.classList.add("aktiv"); rec.start();
    };
  });
}

/* Lage als Text kopieren: zum Weiterdenken mit einem Menschen oder in einem KI-Chat */
$("#weiterdenken").onclick = async () => {
  const d = S.d; if (!d) return;
  const z = d.engpass_zeit, l = d.monatsziele, heute = d.woche.tage.find(t => t.heute);
  const t = ["Hier ist meine Lage aus dem Dojo (" + d.stand.slice(0, 16).replace("T", " ") + "):",
    "Engpass: " + (d.engpass ? ohneTag(d.engpass.text) : "–"),
    `Am Engpass: diese Woche ${std(z.woche_min)} von ${std(z.ziel_min)}, heute ${z.heute_min} Min` + (z.ausweich_name ? `; ${z.ausweich_name} diese Woche ${std(z.ausweich_woche_min)}` : ""),
    "Der eine Schritt: " + (d.aufgaben.erste ? d.aufgaben.erste.id + " " + ohneTag(d.aufgaben.erste.schritt || d.aufgaben.erste.aufgabe) : "–"),
    "Heute geplant: " + (heute && heute.ids.length ? heute.ids.map(i => { const x = aufgabe(i); return `${i} ${ohneTag(x.aufgabe)}${x.dauer ? " (" + dauer(x.dauer) + ")" : ""}${x.engpass ? " [Engpass]" : ""}`; }).join("; ") : "nichts"),
    l.monat ? `Monatsziele ${l.monat_name}: ${l.geschafft} von ${l.soll}` : "Monatsziele: keine",
    "Kennzahlen: " + d.kennzahlen.map(k => `${k.name} ${k.wert ?? "?"} von ${k.ziel} ${k.einheit}`).join("; "),
    d.schaetzung.faktor ? `Schätzfaktor: ${nf1.format(d.schaetzung.faktor)}× (${d.schaetzung.anzahl} Aufgaben)` : "Schätzfaktor: noch keine Messung",
    "Schieberegal: " + (d.aufgaben.regal.map(x => `${x.id} ${ohneTag(x.aufgabe)} (${x.tage} Tage${x.engpass ? ", Engpass" : ""})`).join("; ") || "leer"),
    "Offene Zusagen: " + (d.commitments.offen.map(x => `${x.id} ${x.zusage} bis ${x.bis}`).join("; ") || "keine"),
    "Signale: " + d.interventionen.map(i => nurText(i.text)).join(" | "), "", "Meine Frage: "].join("\n");
  try { await navigator.clipboard.writeText(t); toast("Lage kopiert. Füg sie in einen Chat ein und schreib deine Frage dazu."); }
  catch (e) { toast("Kopieren ging nicht: " + e.message); }
};

laden().then(() => { if (!location.search.includes("still")) setTimeout(() => blase(S.d.interventionen[0].text), 700); })
  .catch(e => { $("#dojo").innerHTML = `<div class="hinweisbox"><b>Das Dojo lädt nicht.</b> ${esc(e.message)}</div>`; });
setInterval(() => { if (!$("#ritual").classList.contains("offen") && !["TEXTAREA", "INPUT"].includes(document.activeElement.tagName)) laden().catch(() => {}); }, 300000);
