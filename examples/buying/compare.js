"use strict";

const $ = id => document.getElementById(id);
const slots = ["N", "A", "B"];
const node = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
function button(label, click) {
  const b = node("button", label);
  b.type = "button";
  b.addEventListener("click", click);
  return b;
}
function disclosure(label) {
  const el = node("details");
  el.append(node("summary", label));
  return el;
}

let config, draft, revision, previous, panel = "", seq = 0;
const labels = {
  as_of: "Review date", currency: "Currency", task: "Buyer’s task (context only)", mode: "Comparison mode",
  goal: "Measured goal", cost_currency: "Repair and residual currency", minimum_output_unit: "Output unit",
  protocol: "Test protocol", destination: "Destination city", budget: "All-in budget",
  minimum_output: "Minimum output", minimum_ram_gb: "Minimum RAM (GB)",
  minimum_ssd_gb: "Minimum storage (GB)", minimum_battery_pct: "Minimum battery health (%)",
  discount_bps: "Discount hurdle (basis points)", stress_bps: "Adverse change (basis points)",
  max_age_days: "Maximum evidence age in days", driver: "Preference criterion",
  variant: "Exact model and variant", unit: "Unit ID", grade: "Condition class",
  listing_id: "Listing ID", day: "Observation date", source: "Source ID", price: "Item price",
  unconditional: "Unconditional price", in_stock: "Available", item: "Quoted item price",
  fees: "Other required charges", tax: "Additional tax", total: "Printed delivered total",
  repair: "Repair estimate", basis: "Measurement evidence", ram_gb: "Installed RAM (GB)",
  ssd_gb: "Storage (GB)", battery_pct: "Battery health (%)", wear: "Condition notes",
  risk: "Residual risk", support_months: "Months of support remaining", activation_clear: "Activation lock cleared",
  depreciation_note: "Depreciation and useful life review", depreciation_pct: "Depreciation estimate (%)",
  residual_value: "Residual value estimate", amount: "Extra willingness to pay",
  tier: "Preference tier (A highest)", text: "Buyer words", quote: "Exact source quote",
  target: "Proposed target", offer: "Selected offer", predicate: "Comparison", ask: "Asking price",
};
const groupLabels = {listing:"Listing", delivery:"Delivered cost", test:"Measured capability",
  inspection:"Inspection and repair", preference:"Preference evidence"};

function clearValues(object, path, fields) {
  for (const name of fields) {
    if (!(name in object)) continue;
    object[name] = null;
    const el = $(path + "-" + name);
    if (el) el.value = "";
  }
}

function moneyLabels() {
  const label = (id, name, unit) => {
    $(id).labels[0].firstChild.textContent = name + " · " + (unit || "unknown currency");
  };
  label("buyer-budget", "Budget", draft.buyer.budget_currency);
  for (const k of ["A", "B"]) {
    label(k + "-inspection-repair", k + " · repair estimate", draft.offers[k].inspection.cost_currency);
  }
}

function field(parent, object, key, kind, path, customLabel) {
  const id = path + "-" + key;
  let input;
  const label = node("label", customLabel || labels[key] || key[0].toUpperCase() + key.slice(1).replaceAll("_", " "));
  const protocol = key === "protocol";
  if (Array.isArray(kind) || kind === "flag" || protocol) {
    input = node("select");
    input.add(new Option("Unknown", ""));
    const choices = protocol ? Object.keys(config.protocols) : kind === "flag" ? [true, false] : kind;
    for (const option of choices) {
      const name = protocol ? config.protocols[option][0] : kind === "flag" ? (option ? "Yes" : "No") : option;
      input.add(new Option(name, option));
    }
    if (object[key] != null && !choices.includes(object[key])) {
      input.add(new Option("Unsupported · " + object[key], object[key]));
    }
  } else if (kind === "words" || ["task", "reason", "wear", "depreciation_note"].includes(key)) {
    input = node("textarea");
    input.rows = 2;
  } else {
    input = node("input");
    input.type = kind === "date" ? "date" : ["text","city"].includes(kind) ? "text" : "number";
    if (input.type === "number") {
      input.step = "1";
      input.min = ["positive", "age"].includes(kind) ? "1" : "0";
    }
  }
  input.placeholder = "Unknown";
  input.id = id;
  input.value = object[key] ?? "";
  input.addEventListener("input", () => {
    object[key] = input.value === "" ? null : kind === "flag" ? input.value === "true" :
      input.type === "number" ? Number(input.value) : input.value;
    if (key === "protocol" && object !== draft.buyer) {
      clearValues(object, path, ["value", "source", "basis"]);
    }
    if (key === "minimum_output_unit") clearValues(object, path, ["minimum_output"]);
    // Changing a denomination is not a conversion. Keep other records in their own units.
    if (key === "currency" && object !== draft) {
      clearValues(object, path, ["price","ask","amount","item","shipping","tax","fees","total"]);
    }
    if (key === "budget_currency") clearValues(object, path, ["budget"]);
    if (key === "cost_currency") clearValues(object, path, ["repair","residual_value"]);
    if (key.endsWith("currency")) moneyLabels();
    changed();
  });
  label.htmlFor = id;
  label.append(input);
  parent.append(label);
}
function fields(parent, obj, spec, path, skip=[]) {
  for (const [key, kind] of Object.entries(spec)) {
    if (!skip.includes(key)) field(parent, obj, key, kind, path);
  }
}
function editor() {
  const body = $("inputs");
  const quick = node("div", null, "quick");
  body.replaceChildren(quick);
  field(quick, draft.buyer, "mode", config.buyer.mode, "buyer");
  field(quick, draft.buyer, "goal", config.buyer.goal, "buyer");
  field(quick, draft.buyer, "budget", "positive", "buyer", "Budget · " + draft.currency);
  for (const slot of ["A", "B"]) {
    field(quick, draft.offers[slot].inspection, "repair", "money", slot + "-inspection",
      slot + " · repair estimate");
  }
  moneyLabels();
  quick.append(node("p", "Change one estimate, then compare. Repair is separate from the delivered quote. Qualt ranks preference only.", "hint"));
  const tabs = node("div", null, "tabs");
  const detail = node("div");
  detail.id = "fields";
  for (const name of ["Brief", "N", "A", "B", "Market", "RAM"]) {
    const b = button(name, () => {
      panel = panel === name ? "" : name;
      for (const child of tabs.children) child.setAttribute("aria-pressed", child.textContent === panel);
      showPanel(detail);
    });
    b.id = "panel-" + name;
    b.setAttribute("aria-pressed", panel === name);
    b.setAttribute("aria-controls", "fields");
    tabs.append(b);
  }
  body.append(tabs, detail);
  showPanel(detail);
}
function showPanel(el) {
  el.replaceChildren();
  if (!panel) {
    el.append(node("p", "Open the brief, new reference N, a used unit, market rows or a scoped RAM request.", "note"));
  } else if (panel === "Brief") {
    el.append(node("h3", "Buyer brief"),node("p", "100 basis points equals 1%. Use the same currency throughout. Changing a record’s currency or measurement unit clears its amounts. Enter fresh observations.", "note"));
    field(el, draft, "as_of", "date", "case");
    field(el, draft, "currency", ["IDR","USD"], "case");
    fields(el, draft.buyer, config.buyer, "buyer", ["mode","goal","budget"]);
    for (const slot of ["A", "B"]) {
      const pref = disclosure("Premium for " + slot);
      fields(pref, draft.premium[slot], config.premium, "premium-" + slot);
      el.append(pref);
    }
  } else if (panel === "RAM") {
    const label = node("label");
    const toggle = node("input");
    toggle.id = "use-edit";
    toggle.type = "checkbox";
    toggle.checked = !!draft.ram_edit;
    label.append(toggle, document.createTextNode(" Propose one RAM correction"));
    toggle.addEventListener("change", () => {
      draft.ram_edit = toggle.checked ? {offer:"A",target:"A",predicate:"gte",value:null,text:null,quote:null} : null;
      changed();
      showPanel(el);
      $("use-edit").focus();
    });
    el.append(label, node("p", "Use one direct request such as “I need RAM at least 20 GB” and quote “RAM at least 20 GB”. Match the selected offer and target.", "note"));
    if (draft.ram_edit) fields(el,draft.ram_edit,config.edit,"edit");
  } else if (panel === "Market") {
    el.append(node("h3", draft.peers.length + " asking prices"),node("p", "Use exact variants and condition classes. Each listing needs an independent ID.", "note"));
    draft.peers.forEach((p, index) => {
      const row = disclosure((index+1) + " · " + (p.seller || "New observation"));
      fields(row, p, config.peer, "peer-" + index);
      row.append(button("Remove observation", () => {
        draft.peers.splice(index, 1);
        changed();
        showPanel(el);
      }));
      el.append(row);
    });
    el.append(button("Add observation", () => {
      draft.peers.push(Object.fromEntries(Object.keys(config.peer).map(k => [k,null])));
      changed();
      showPanel(el);
      el.querySelector("details:last-of-type").open = true;
      el.querySelector("details:last-of-type input").focus();
    }));
  } else {
    const slot = panel;
    const row = draft.offers[slot];
    el.append(node("h3", slot === "N" ? "New reference" : "Used offer " + slot));
    el.append(node("p", "Match the seller, model, unit and quote. A new test protocol needs a fresh result and source. Changing a record’s currency clears its amounts.", "note"));
    for (const [group, label] of Object.entries(groupLabels)) {
      const box = disclosure(label);
      box.id = slot + "-" + group;
      fields(box, row[group], config.groups[group], slot + "-" + group,
             group === "inspection" && slot !== "N" ? ["repair"] : []);
      el.append(box);
    }
    const identity = disclosure("Unit identity");
    fields(identity,row,config.identity,slot + "-identity");
    el.append(identity);
  }
}

const names = keys => keys.length ? keys.join(" and ") : "None confirmed";
const amount = x => {
  if (x == null) return null;
  const [n, d=1] = String(x).split("/");
  return Number(n)/Number(d);
};
const fmt = (value, digits=2) => value == null ? "Unknown" :
  amount(value).toLocaleString("en-US", {maximumFractionDigits:digits});
const money = x => x == null ? "Unknown" : (draft.currency === "IDR" ? "Rp" : "$") + fmt(x);
const multiple = x => x == null ? "Unknown" : fmt(x,4) + "×";
function table(target, headers, records, leads=[]) {
  const t = node("table");
  const tr = t.createTHead().insertRow();
  headers.forEach(name => {
    const h = node("th", name);
    h.scope = "col";
    tr.append(h);
  });
  const tbody = t.createTBody();
  for (const [slot, ...fields] of records) {
    const r = tbody.insertRow();
    if (leads.includes(slot)) r.className = "lead";
    const h = node("th", slot + " · " + draft.offers[slot].unit);
    h.scope = "row";
    r.append(h);
    fields.forEach((value,i) => {
      const td = node("td",value);
      td.dataset.label = headers[i+1];
      r.append(td);
    });
  }
  $(target).replaceChildren(t);
}
function statusLine(label, status, detail) {
  const p = node("p", label + " ");
  p.append(node("span",status, "tag" + (status === "BUY_ELIGIBLE" || status === "INSPECT" ? "" : " hold")));
  p.append(document.createTextNode(" " + detail));
  return p;
}

function summary(result) {
  const a = result.answer, s = a.sensitivity, h = $("summary");
  const metric = {"Output per cost":"leads on measured value", "Least spend":"costs least", "Most output":"delivers the most output"};
  const heading = !a.selected.length ? "No supported lead" :
    a.selected.length > 1 ? names(a.selected) + " tie" :
    a.mode === "Integrated" && a.preference_used ? names(a.quant) + " tie · " + a.selected[0] + " leads on preference" :
    a.selected[0] + " " + (a.mode === "Qualt" ? "leads on preference" : metric[a.goal]);
  h.dataset.kind = ["ABSTAIN","PROVISIONAL"].includes(a.status) ? "hold" : "ok";
  h.replaceChildren(node("p",a.mode + (a.mode === "Qualt" ? "" : " · " + a.goal) + " · " + a.status.replaceAll("_"," ") + " · " + draft.as_of,"label"),
    node("h2",heading),node("p",a.basis,"decision"));
  if (a.selected.length === 1) {
    const r = result.offers[a.selected[0]];
    h.append(node("p",draft.offers[a.selected[0]].variant + " · " + money(r.all_in) + " all-in · " + fmt(r.capacity) + " " + result.output_unit,"data"));
    if (r.review && a.mode !== "Qualt") {
      h.append(statusLine("Unit review", r.review, r.next === a.next ? "" : r.next));
    }
  }
  if (s) {
    const verdict = s.robust == null ? "Uncertainty is untested." :
      s.robust ? "The lead survives this scenario." : "The lead can disappear in this scenario.";
    const budget = s.first_losing_all_in > s.budget ? " The budget binds at " + money(s.budget) + "." : "";
    h.append(node("p", "With output fixed, " + s.leader + " loses on value to " + names(s.runners) +
      " at " + money(s.first_losing_all_in) + " all-in." + budget + (draft.buyer.stress_bps == null ? " " : " " + fmt(draft.buyer.stress_bps/100) + "% stress test. ") + verdict, "risk"));
  }
  h.append(node("p",a.next,"note"));
  if (a.mode === "Integrated" && names(a.quant) !== names(a.preference)) {
    h.append(node("p","Measured value · " + names(a.quant) + ". Preference · " +
      names(a.preference) + ". Preference can refine an exact economic tie.", "note"));
  }
  if (a.limitations.length) h.append(node("p",a.limitations.join(" "),"warn"));
  $("mobile-verdict").textContent = heading + " · " + a.status.toLowerCase().replaceAll("_"," ");
  if (a.pending.length) h.append(node("p", "Incomplete evidence for " + names(a.pending) + ".", "warn"));
  if (result.ram_edit.status !== "NONE") h.append(statusLine("RAM edit",result.ram_edit.status,result.ram_edit.reason));
}
function comparison(result) {
  const rows = result.offers, a = result.answer, u = result.output_unit;
  const protocol = config.protocols[draft.buyer.protocol];
  $("test-label").textContent = draft.buyer.task + " · " + protocol[0] + ". Required output " +
    fmt(draft.buyer.minimum_output) + " " + (draft.buyer.minimum_output_unit || "(unit unknown)") + ". All-in includes repair.";
  table("actual", ["Unit","Item","Delivered","Repair","All-in",u,"Fit","Budget"],
    slots.map(k => {
      const r = rows[k];
      return [k, money(r.price), money(r.delivered),money(r.repair),money(r.all_in),fmt(r.capacity),r.fit,
        r.affordable == null ? "Unknown" : r.affordable ? "Within" : "Over"];
    }),a.mode === "Qualt" ? [] : a.quant);
  $("choices").textContent = "Least spend · " + names(a.least_spend) +
    "    /    Most output · " + names(a.most_output) + "    /    Best output per cost · " + names(a.best_value);
  $("anchor").textContent = "Linear estimates for the selected test only. Buyer-selected new reference N · " + fmt(rows.N.capacity) + " " + u + " at " + money(rows.N.all_in) + " all-in.";
  table("relative", ["Unit","Cost at N output","Output at N cost","Cost per "+u,"Value vs N"],
    slots.map(k => {
      const e = rows[k].economics;
      return [k,money(e.cost_at_new_output),fmt(e.output_at_new_cost,3),money(e.cost_per_output),multiple(e.relative_value)];
    }));
  $("protocol-detail").textContent = protocol[2] + " Stress changes both measured outputs and both prices in opposite directions by " +
    (draft.buyer.stress_bps == null ? "an unspecified amount" : fmt(draft.buyer.stress_bps/100)+"%") + ". This is a scenario, not a probability.";
}
function explain(result) {
  const rows = result.offers;
  $("preference").replaceChildren(node("p", (draft.buyer.driver || "No selected criterion") +
    " · strongest supported tier for " + names(result.answer.preference) +
    ". Tier A ranks highest." + (result.answer.mode === "Quant" ? " Preferences do not affect Quant." : ""), "note"));
  $("audit").replaceChildren();
  $("screens").replaceChildren();
  for (const k of slots) {
    const r = rows[k], raw = draft.offers[k], pref = r.preference;
    const item = node("div",null,"unit");
    item.append(node("h3", k + " · " + raw.variant),node("p", pref ? "Tier " + pref.tier + " · " + pref.reason : "No matched preference evidence."));
    item.append(node("p", "Inspection notes · " + (r.condition_note || "Unknown") +
      "  /  Residual value · " + money(r.residual_value) + "  /  Depreciation · " +
      (r.depreciation_pct == null ? "Unknown" : fmt(r.depreciation_pct) + "%"), "note"));
    $("preference").append(item);
    const audit = disclosure(k + " · " + raw.unit + " · " + r.fit);
    audit.append(node("p", "Minimum RAM " + r.minimum_ram_gb + " GB. " +
      (r.failures.concat(r.inspection_gaps,r.evidence_gaps).join(" ") || "No reported gaps in the required checks.")));
    audit.append(node("p","Raw inputs, including unmatched records","note"),node("pre",JSON.stringify(raw,null,2)));
    $("audit").append(audit);
    if (k === "N") continue;
    const box = node("div",null,"screen");
    box.id = "screen-" + k;
    box.append(node("h3", k + " · " + raw.unit));
    const d = r.d141, f = r.d142;
    if (d) {
      const reduction = d.reduction_to_p25 == null ? "" :
        " Reaching the lower quartile requires " + money(d.reduction_to_p25) + " less in price plus repair.";
      box.append(statusLine("D141 · Quant",d.status,d.reason + reduction));
      box.append(node("p","Effective ask " + money(d.effective_ask) + " · lower quartile " +
        money(d.market.p25) + " · median " + money(d.market.median) + " · upper quartile " +
        money(d.market.p75) + " · " + d.market.count + " matched / " + d.market.sellers + " sellers", "data"));
      box.append(node("p","Value vs new sticker " + multiple(d.relative_value) +
        " · under stress " + multiple(d.stressed_value),"data"));
      for (const [label, item] of [["Objective",f.objective],["Personal",f.personal]]) {
        if (!item) continue;
        const gap = item.reduction > 0 ? " Reduce by at least " + money(item.reduction) + "." : "";
        box.append(statusLine("D142 · " + label,item.status, "Cap " + money(item.ceiling) + ". " + item.reason + gap));
      }
      box.append(node("p","All-in " + money(r.all_in) + " · new sticker at this output " + money(r.economics.new_sticker_at_output) +
        " · after hurdle " + money(f.hurdle_ceiling) + " · used median " + money(f.market.median) +
        " · " + f.market.count + " matched / " + f.market.sources + " sources", "data"));
      if (f.personal) box.append(node("p","Declared premium " + money(f.wtp) + (f.relies_on_premium ? ". Personal eligibility depends on this premium." : "."), "data"));
    } else box.append(node("p","No quantitative buying screen was requested in Qualt mode."));
    box.append(statusLine("Next step",r.review,r.next));
    $("screens").append(box);
  }
  $("trace").textContent = JSON.stringify({offers:result.offers,answer:result.answer,peers:draft.peers},null,2);
}

function state(kind, message) {
  $("state").dataset.kind = kind;
  $("state").textContent = message;
}
function changed() {
  ++seq;
  revision = null;
  $("mobile-verdict").textContent = "Pending edits";
  $("results").hidden = true;
  $("draft").hidden = false;
  $("inputs-link").removeAttribute("href");
  $("receipt-link").removeAttribute("href");
  history.replaceState(null, "", "/compare");
  state("draft","Edited · compare to update the result.");
}
function display(doc, rebuild) {
  const {case:input, result} = doc.payload;
  // Retain the object referenced by live fields on a normal re-evaluation.
  if (rebuild) {
    draft = input;
    editor();
  }
  revision = doc.revision;
  summary(result);
  if (previous && previous.revision !== revision) {
    const prior = previous.payload.result;
    const same = slots.filter(k => JSON.stringify(prior.offers[k]) === JSON.stringify(result.offers[k])
      && JSON.stringify(previous.payload.case.offers[k]) === JSON.stringify(input.offers[k]));
    const label = "Previous review · " + names(prior.answer.selected) + ". " +
      (same.length ? "Unchanged unit records and outcomes · " + names(same) + "." : "All three units have changes.");
    const change = node("p", label + " ", "note");
    const link = node("a", "Reopen previous revision");
    link.href = "/compare?rev=" + previous.revision;
    change.append(link);
    $("summary").append(change);
  }
  previous = structuredClone(doc);
  comparison(result);
  explain(result);
  $("inputs-link").href = "/compare/inputs/" + revision + ".json";
  $("receipt-link").href = "/compare/receipt/" + revision + ".json";
  $("receipt-link").textContent = doc.proof ? "Download signed receipt" : "Download receipt";
  $("public-key").hidden = !doc.proof;
  $("identity").textContent = (doc.proof ? "Locally signed" : "In memory · unsigned") + " · " + revision.slice(0,12);
  history.replaceState(null,"","/compare?rev=" + revision);
  $("results").hidden = false;
  $("draft").hidden = true;
  state("ready", "Reviewed · " + result.answer.mode + " · " + draft.currency);
}
async function request(path, body) {
  const response = await fetch("/compare/" + path, body == null ? {} :
    {method:"POST",headers:{"Content-Type":"application/json"},body});
  const data = await response.json();
  if (!response.ok) throw Error(data.error || "Review failed.");
  return data;
}
async function review(path, body, rebuild=true) {
  if (path === "open") changed();
  const current = ++seq;
  state("waiting","Checking inputs…");
  try {
    const doc = await request(path,body);
    if (current !== seq) return;
    display(doc,rebuild);
    if (!rebuild && matchMedia("(max-width: 920px)").matches) $("analysis").focus();
  } catch (error) {
    if (current === seq) state("error",error.message);
  }
}
$("editor").addEventListener("submit", event => {
  event.preventDefault();
  review("evaluate",JSON.stringify(draft),false);
});
$("open").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", () => {
  const file = $("file").files[0];
  if (file && file.size <= 192 * 1024) review("open", file);
  else if (file) { changed(); state("error","The JSON file exceeds 192 KiB."); }
  $("file").value = "";
});
$("reset").addEventListener("click", () => {
  panel = "";
  review("evaluate", JSON.stringify(config.sample));
});
async function start() {
  config = await request("config");
  const rev = new URLSearchParams(location.search).get("rev");
  if (rev !== null) {
    if (!/^[a-f0-9]{64}$/.test(rev)) throw Error("Invalid revision. Open your file or load the example.");
    await review("snapshot/" + rev + ".json");
  } else await review("evaluate", JSON.stringify(config.sample));
}
start().catch(e => state("error",e.message));
