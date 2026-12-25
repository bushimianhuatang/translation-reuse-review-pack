/* The file contains one CSP-hashed executable script, including its data.
   Saved decisions and local one-field tests have separate display paths. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const E = (tag, cls = "", text = null) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== null) node.textContent = text;
    return node;
  };
  const put = (id, text) => { $(id).textContent = text; };
  const attr = (node, key, value) => node.setAttribute(key, String(value));
  const pressed = (node, value) => attr(node, "aria-pressed", value);
  const on = (node, fn) => node.addEventListener("click", fn);
  const action = (name, cls, fn) => {
    const button = E("button", cls, name);
    button.type = "button";
    on(button, fn);
    return button;
  };
  const svgNS = document.querySelector("svg").namespaceURI;
  const svg = (tag, props) => {
    const n = document.createElementNS(svgNS, tag);
    for (const [name, value] of Object.entries(props)) attr(n, name, value);
    return n;
  };
  const paths = {
    left: "M14 6l-6 6 6 6", right: "M10 6l6 6-6 6",
    up: "M6 14l6-6 6 6", down: "M6 10l6 6 6-6",
    arrow: "M3 12h17m-6-6 6 6-6 6", "arrow-down": "M12 3v17m-6-6 6 6 6-6",
    close: "M6 6l12 12M6 18 18 6",
    grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    archive: "M3 4h18v5H3zM5 9v11h14V9m-9 4h4",
    chart: "M4 20V9h3v11zm7 0V4h3v16zm7 0v-7h3v7z",
    switch: "M3 8h17l-4-4M21 16H4l4 4",
    fork: "M5 20v-6c0-6 14-2 14-9m-4 3 4-4 3 4M5 14V4M2 7l3-3 3 3",
    save: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
    list: "M8 5h13M8 12h13M8 19h13M3 5h.5M3 12h.5M3 19h.5",
    receipt: "M5 3v18l3.5-2 3.5 2 3.5-2 3.5 2V3zm4 5h6m-6 4h6",
    keep: "M4 12l5 5L20 6", replace: "M3 8h17l-4-4M21 16H4l4 4",
    block: "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M6 6l12 12",
    review: "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M12 7v5l3 2",
    clue: "M3 10a7 7 0 1 0 14 0 7 7 0 1 0-14 0m12 5 6 6M10 7v4m0 2h.1",
    bulletin: "M3 9v6h4l11 4V5L7 9zm4 6v5h4l-1-4M21 9v6",
    editor: "M4 16 16 4l4 4L8 20H4zm9-9 4 4M14 20h6",
    load: "M4 4h16M6 4v16m12-16v16M4 20h16m-8-13v7m-3-3 3 3 3-3m-6 6h6",
    remove: "M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3m-5 4v7m4-7v7",
    handoff: "M3 7h13m-4-4 4 4-4 4M21 17H8m4-4-4 4 4 4",
    public: "M3 11 21 3l-7 18-3-8zm8 2L21 3",
    unlocked: "M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0m-4 8v2",
    ready: "M4 5h12M4 11h7M4 17h4M13 16l3 3 5-7",
    hidden: "M3 3l18 18M9 5a6 6 0 0 1 9 5v3M5 8v5l-2 4h13M10 20h4",
    applied: "M3 4h18l-7 8v7l-4 2v-9z",
    recovered: "M4 10a8 8 0 1 1 1 7M4 4v6h6M12 8v5h4",
    invited: "M3 5h18v14H3zM4 6l8 7 8-7",
    silent: "M3 9h4l5-5v16l-5-5H3zM16 9l5 6m0-6-5 6",
    gap: "M8 8a4 4 0 1 1 6 3.5C12 13 12 13 12 15m0 4h.1"
  };
  function icon(name) {
    const n = svg("svg", {viewBox:"0 0 24 24", class:"ico", "aria-hidden":true});
    n.append(svg("path", {d:paths[name] || paths.receipt}));
    return n;
  }

  // A small illustration of an action specification, not a clickable mock control.
  function illustration(effect, host = "drawing") {
    const art = svg("svg", {viewBox:"0 0 180 154", fill:"none"});
    const line = (d, stroke, width = 1.7) => svg("path", {d, stroke, "stroke-width":width, "stroke-linecap":"round"});
    const sheet = (x,y,w,h,angle,fill,stroke) => svg("rect", {
      x,y,width:w,height:h,rx:9,fill,stroke,"stroke-width":1.8,transform:"rotate("+angle+" 92 82)"
    });
    art.append(
      line("M11 58h12M17 52v12m112-47h14m-7-7v14M23 125h8m-4-4v8", "#83b4a2"),
      line("M25 21l5 8 8 4-8 4-5 8-4-8-8-4 8-4z", "#f3ce64"),
      sheet(54,32,77,100,-13,"#165d53","#80c3a9"),
      sheet(54,26,77,100,0,"#84bda5","#0d453c"),
      sheet(57,21,76,99,11,"#e2f6e9","#0e433a")
    );
    const text = svg("g",{transform:"rotate(11 92 82)"});
    text.append(svg("rect",{x:69,y:35,width:24,height:15,rx:3,fill:"#156555"}),
      line("M101 38h19m-19 8h13M70 61h48M70 71h43M70 81h32M70 102h17","#629c8b",3));
    const seal = svg("g",{transform:"translate(125 103) rotate(-9)"});
    seal.append(svg("circle",{cx:0,cy:0,r:34,fill:"#f5d36e",stroke:"#083e38","stroke-width":3}),
      svg("circle",{cx:0,cy:0,r:28,stroke:"#ba9037","stroke-width":1.1}),
      svg("path",{d:paths[effect] || paths.receipt,transform:"translate(-18 -18) scale(1.5)",
        stroke:"#113f36","stroke-width":2.2,"stroke-linejoin":"round","stroke-linecap":"round"}));
    art.append(text,seal,line("M154 45l9-7m-6 16 12-2M150 36l4-9","#f6d56c",2.6));
    $(host).replaceChildren(art);
  }

  let data, cases, index, item, decision, raw, side = "after", view = "hits", filter = "all";
  let quick = [], groups, rejection, entries;
  function unavailable(stage = "evidence") {
    console.error("Review unavailable during " + stage + ". Check the embedded archive and script.");
    if ($("panel").open) $("panel").close();
    $("review").hidden = true;
    $("compare").disabled = true;
    $("problem").hidden = false;
    put("live", "Review unavailable. Check the embedded archive.");
  }
  function requireData(condition) {
    if (!condition) throw new Error("Incomplete archived review");
  }
  function forVersion(which) {
    const at = item[which].version;
    return item.evidence.hits.map(h => h.record).filter(r =>
      r.kind === "action" && r.surface === item.surface && r.first <= at && at <= r.last);
  }
  const span = r => r.first === r.last ? "v"+r.first : "v"+r.first+"–"+r.last;
  function versionText(which) {
    const cards = forVersion(which);
    return cards.length === 1 ? cards[0].note : item[which].action;
  }
  // Reader aids for exact displayed strings. Never used as target proposals.
  const meanings = new Map([["发布","Publish"],["解除锁定","Unlock"],["送审","Send for review"]]);
  const english = text => item.source === "Release" && item.locale === "zh-CN" && meanings.get(text);
  function labelGloss() {
    for (const [id,text] of [["old-gloss",item.old],["target-gloss",decision.target]]) {
      const gloss = english(text);
      $(id).hidden = !gloss;
      put(id,gloss || "");
    }
    const pending = groups.used.find(h => h.kind === "term" && h.record.status === "pending" &&
      english(h.record.target) && decision.reason.includes(h.record.target));
    $("proposal").hidden = !pending;
    put("proposal",pending ? "Pending only · “"+pending.record.target+"” means “"+meanings.get(pending.record.target)+"”." : "");
  }
  function tag(text, cls) { return E("span","tag "+cls,text); }
  function facts(pairs) {
    const list = E("dl","fact-list");
    for (const [name,value,mono] of pairs) {
      list.append(E("dt","",name),E("dd",mono ? "mono" : "",String(value)));
    }
    return list;
  }
  function disclosure(label, file, text) {
    const details = E("details","raw");
    const pre = E("pre","",text);
    pre.tabIndex = 0;
    details.append(E("summary","",label),E("p","mono path",file),pre);
    return details;
  }
  function focusAt(node, position = "start") {
    node.focus({preventScroll:true});
    node.scrollIntoView({block:position});
  }
  function selectCase(nextIndex, which) {
    try {
      requireData(Number.isInteger(nextIndex) && nextIndex >= 0 && nextIndex < cases.length);
      requireData(which === "before" || which === "after");
      index = nextIndex;
      item = cases[index];
      side = which;
      decision = item[side];
      raw = data.raw[item.bucket];
      const q = item.evidence, d = decision;
      requireData(q.count > 0 && q.hits.length === q.count && q.bucket === item.bucket);
      requireData(d.version && paths[d.outcome] && d.handoff.request.version === d.version &&
        d.handoff.request.id === item.id && d.handoff.receipt === q.receipt);
      requireData(raw.bundle && raw.verify && raw.cite && q.hits.every(h => raw.sources[h.id]));
      rejection = new Map(d.rejected.map(r => [r.id,r.reason]));
      groups = {
        all:q.hits, used:q.hits.filter(h => d.support.includes(h.id)),
        aside:q.hits.filter(h => rejection.has(h.id))
      };
      requireData(groups.used.length === d.support.length && groups.aside.length === rejection.size);
      $("what-if").hidden = !selectedTest();
      put("position", String(index+1).padStart(2,"0")+" / "+String(cases.length).padStart(2,"0"));
      put("question", item.question);
      for (const [i,node] of quick) pressed(node, index === i);
      $("browse").dataset.active = String(!quick.some(([i]) => i === index));
      put("product", item.product);
      put("control", item.control.replace("-"," "));
      put("location", item.surface);
      put("source",item.source);
      const effects = forVersion(side);
      illustration(effects.length === 1 ? effects[0].effect : "gap");
      for (const k of ["before","after"]) {
        put("v-"+k,"v"+item[k].version);
        put("a-"+k,versionText(k));
        pressed($(k),side === k);
      }
      put("period","v"+d.version+" · Local rule decision");
      put("locale","EN → "+item.locale);
      $("decision").dataset.outcome = d.outcome;
      $("verdict-title").replaceChildren(icon(d.outcome),E("span","",d.label));
      put("old",item.old);
      $("old").lang = item.locale;
      $("old").className = item.old.length > 6 ? "long" : "";
      put("target",d.target === null ? "No label selected" : d.target);
      $("target").lang = d.target === null ? "en" : item.locale;
      $("target").className = d.target === null ? "none" : d.target.length > 6 ? "long" : "";
      put("new-label",d.human ? "Human decision needed" : "Review draft");
      labelGloss();
      $("reason").replaceChildren(...d.reason.split(/(\b(?:term|change)-\d+\b)/)
        .map((text,i) => E("span",i%2 ? "term-id" : "",text)));
      spotlight();
      put("change",item.change);
      put("next-step",d.next);
      put("trail",item.source+"  /  "+item.surface+"  /  v"+d.version);
      put("query","Query “"+q.query+"” · "+q.count+" retrieved records");
      $("reference").open = false;
      $("comparison").replaceChildren(
        E("p","",d.match ? "Outcome and target match the annotated reference." : "This result differs from the annotated reference."),
        facts([["Component",item.component,true],["Action",d.action],["Old label reuse",d.reuse],
          ["Reference outcome",d.expected],["Reference IDs",d.required.join(", "),true],
          ["Cited IDs",d.support.join(", "),true],["Decision code",d.code,true]]),
        E("p","fine","A match measures agreement with this synthetic test case. A reviewer still decides whether the wording works."));
      buildList();
      showReceipt();
      showView("hits");
      put("live",item.source+" on "+item.surface+", version "+d.version+". "+d.label+". "+(d.target || "No target selected.")+" "+d.reason);
    } catch {
      unavailable("selection");
    }
  }

  // Highlight evidence already used or rejected by the supplied policy.
  // Date ranges alone cannot confer permission. No outcome is inferred here.
  function spotlight() {
    const box = $("spot"), d = decision;
    const oldTerm = groups.used.find(h => h.kind === "term" && h.record.status === "approved" &&
      h.record.target === item.old && item.before.support.includes(h.id) &&
      rejection.has(h.id) && h.record.first <= d.version && d.version <= h.record.last);
    const approved = groups.used.find(h => h.kind === "term" && h.record.status === "approved" &&
      h.record.target === d.target && !rejection.has(h.id));
    const excluded = groups.used.find(h => h.kind === "term" && rejection.has(h.id)) || groups.used.find(h => rejection.has(h.id));
    const featured = oldTerm || approved || excluded;
    box.hidden = !featured;
    box.replaceChildren();
    if (!featured) return;
    const r = featured.record;
    let heading = featured.kind === "term" ? "Term record" : "Action record";
    let detail = rejection.get(featured.id) || r.note;
    if (oldTerm) {
      heading = "In date, yet ruled out";
      detail = "“"+r.target+"” · "+span(r)+". "+detail;
    } else if (approved) {
      heading = "Approved for this action";
      detail = "“"+r.target+"” · "+span(r)+". "+r.note;
    } else if (r.kind === "term") {
      heading = r.status[0].toUpperCase()+r.status.slice(1)+" · "+span(r);
      detail = "“"+r.target+"”  "+detail;
    }
    box.dataset.hit = featured.id;
    box.dataset.positive = String(!rejection.has(featured.id));
    const text = E("span");
    text.append(E("strong","",heading+" · "+featured.id),E("small","",detail));
    box.append(icon(approved === featured ? "keep" : "clue"),text,icon("right"));
  }

  function buildList() {
    entries = new Map();
    const records = $("records");
    records.replaceChildren();
    const ids = new Set(decision.support);
    // Sort by relevance to this decision, retaining every hit.
    const hits = [...groups.all].sort((a,b) => Number(ids.has(b.id))-Number(ids.has(a.id)));
    for (const h of hits) {
      const row = E("details","hit");
      row.dataset.id = h.id;
      const title = E("summary"), chips = E("span","tags");
      if (ids.has(h.id)) chips.append(tag("Cited","used"));
      if (rejection.has(h.id)) chips.append(tag("Ruled out","aside"));
      title.append(E("span","mono",h.id),E("span","synopsis",h.summary),chips);
      const body = E("div","detail-body");
      if (rejection.has(h.id)) body.append(E("p","excluded","Ruled out for v"+decision.version+". "+rejection.get(h.id)));
      if (ids.has(h.id)) body.append(E("p","",rejection.has(h.id)
        ? "The decision cites this record to explain the history or the exclusion."
        : "The decision cites this record as part of its reasoning."));
      const r = h.record;
      const rows = [
        ["Label",r.source+"  /  "+r.locale], ["Applies to",r.kind === "action" ? r.surface : r.scope+" / "+r.effect],
        ["Version range",span(r)], ["Object ID",h.objectId,true]
      ];
      if (r.kind === "term") rows.splice(1,0,["Term",r.target+" · "+r.status]);
      body.append(facts(rows),disclosure("View original record",h.path,raw.sources[h.id]));
      row.append(title,body);
      records.append(row);
      entries.set(h.id,row);
    }
    const filters = $("filters");
    filters.replaceChildren();
    const common = groups.used.filter(h => rejection.has(h.id)).length;
    const count = common === 1 ? "1 record appears" : common+" records appear";
    put("overlap",common ? count+" in both groups. The decision cites past approvals or rejected options to explain why they do not apply."
      : "Cited records explain the decision. Ruled out records cannot authorize this label here. The groups can overlap.");
    for (const [k,label] of [["all","All"],["used","Cited"],["aside","Ruled out"]]) {
      const b = action(label+" ("+groups[k].length+")","",() => showGroup(k));
      b.dataset.group = k;
      attr(b,"aria-controls","records");
      b.disabled = !groups[k].length;
      filters.append(b);
    }
    showGroup("all");
  }
  function showGroup(which) {
    filter = which;
    const ids = new Set(groups[filter].map(h => h.id));
    for (const node of $("filters").children) pressed(node,node.dataset.group === filter);
    for (const [id,row] of entries) row.hidden = !ids.has(id);
    put("live","Showing "+ids.size+" of "+groups.all.length+" records.");
  }
  function receiptBlock(q,raw,draft = false) {
    const verify = JSON.parse(raw.verify), cite = JSON.parse(raw.cite), bundle = JSON.parse(raw.bundle);
    requireData(verify.ok === true && verify.receiptId === q.receipt && bundle.receipt.receiptId === q.receipt &&
      verify.byteSha256 === data.pin.sha256 && verify.stateRoot === data.pin.stateRoot &&
      cite.pack.byteSha256 === data.pin.sha256 && cite.pack.stateRoot === data.pin.stateRoot && cite.bundleSha256);
    const block = E("div","proof-block");
    block.append(
      E("h3","",draft ? "Receipt for the original records" : "One query for both versions"),
      E("p","",draft ? "Knolo retrieved the original family. The proposed description and the review decision are local to this test." :
        "The saved Knolo query covers this control family. The same receipt serves both versions. The review policy determines which records apply."),
      E("p","","The archived verify output reports “"+verify.integrity+"”. The cite output identifies the bundle and image. Neither evaluates translation quality. This page displays those files without rerunning the CLI."),
      facts([["Query",q.query,true],["Hits",q.count],["Receipt ID",q.receipt,true],
        ["Recorded",bundle.receipt.createdAt,true],["Verify result","ok = "+String(verify.ok)+" · query decision = "+verify.decision],
        ["Cited bundle",cite.bundleSha256,true],["Image SHA-256",data.pin.sha256,true],["State root",data.pin.stateRoot,true]]),
      disclosure("Raw verify output",q.verify,raw.verify),
      disclosure("Raw cite output",q.cite,raw.cite),
      disclosure("Exported receipt bundle",q.bundle,raw.bundle)
    );
    return block;
  }
  function showReceipt() {
    $("receipt").replaceChildren(receiptBlock(item.evidence,raw));
  }
  function showView(next, jump = false) {
    view = next;
    put("ledger-title",view === "hits" ? "Evidence" : "Receipt & cite");
    for (const v of ["hits","receipt"]) {
      $(v).hidden = view !== v;
      pressed($(v+"-view"),view === v);
    }
    if (jump) focusAt($("ledger-title"));
  }

  function panel(title, kind = "") {
    put("panel-title",title);
    $("panel").dataset.kind = kind;
    const body = $("panel-body");
    body.replaceChildren();
    $("panel").showModal();
    $("panel").scrollTop = 0;
    return body;
  }
  // A test is available only for its original request and the exact archived
  // value it varied. No selection here writes to the decision or handoff.
  function selectedTest() {
    if (side !== "after" || !Object.hasOwn(data.localTests,item.id)) return null;
    const test = data.localTests[item.id];
    const source = groups.all.find(h => h.id === test.record)?.record;
    if (item.id === "sharing") {
      requireData(test.observation?.version === test.version && test.observation.card.id === test.record &&
        test.observation.card[test.field] === test.to && test.observation.card.note === source.note);
    } else requireData(!test.observation);
    requireData(source && test.case === item.id && test.version === decision.version &&
      ["status","first","last"].includes(test.field) && source[test.field] === test.from &&
      test.from !== test.to && test.result.outcome !== decision.outcome &&
      ["keep","replace","block","review"].includes(test.result.outcome) &&
      test.result.label && test.result.reason &&
      (test.result.target === null || typeof test.result.target === "string"));
    return {test,source};
  }
  function testTitle(test,source) {
    if (test.field === "status") {
      return test.to === "pending" ? "What if approval were still pending?" : "What if this term were approved?";
    }
    const subject = source.kind === "action" ? "the specification" :
      source.status === "revoked" ? "the withdrawal" : "the approval";
    const change = test.field === "first" ? " started " : " ended ";
    return "What if "+subject+change+(test.to > test.from ? "later?" : "earlier?");
  }
  function whatIf() {
    const selected = selectedTest();
    if (!selected) return;
    const {test,source} = selected;
    const body = panel(testTitle(test,source),"test");
    const context = E("div","test-context");
    context.append(E("span","caps",item.surface+" · "+item.source+" · v"+test.version),
      E("span","mono",test.record+" / "+test.field));
    const subject = source.kind === "term" ? "“"+source.target+"”"+(english(source.target) ? " ("+english(source.target)+")" : "")
      : source.scope+" / "+source.effect;
    const field = {status:"Approval status",first:"First effective version",last:"Last effective version"}[test.field];
    const intro = E("p","test-subject",field+" for "+subject);
    const choices = E("div","test-options");
    attr(choices,"role","group");
    attr(choices,"aria-label","Compare the two inputs. Use the arrow keys to switch.");
    const detail = E("div","test-detail");
    detail.id = "test-detail";
    attr(detail,"aria-live","polite");
    attr(detail,"aria-atomic","true");
    const buttons = [];
    const results = [decision,test.result];
    const labels = ["As recorded","Hypothetical"];
    function pick(i) {
      buttons.forEach((b,n) => pressed(b,i === n));
      const shown = results[i];
      detail.replaceChildren(
        E("strong","",labels[i]+" · "+shown.label),
        E("p","",shown.reason)
      );
      buttons[i].focus({preventScroll:true});
    }
    results.forEach((result,i) => {
      const b = action(null,"test-choice",() => pick(i));
      const heading = E("span","test-choice-title");
      heading.append(E("span","radio"),E("span","",labels[i]));
      const value = i === 0 ? test.from : test.to;
      const fieldValue = E("span","test-value",test.field === "status" ? value : "v"+value);
      const outcome = E("span","test-outcome");
      const key = result.outcome;
      outcome.append(tag(key[0].toUpperCase()+key.slice(1),key));
      const target = E("span","test-target",result.target || "No label selected");
      if (result.target) target.lang = item.locale;
      else target.className += " no-target";
      if (english(result.target)) {
        const gloss = E("span","test-gloss",english(result.target));
        gloss.lang = "en"; target.append(gloss);
      }
      b.append(heading,fieldValue,outcome,target);
      attr(b,"aria-controls",detail.id);
      b.addEventListener("keydown",event => {
        if (event.altKey || event.metaKey || event.ctrlKey) return;
        const left = ["ArrowLeft","ArrowUp","Home"].includes(event.key);
        const right = ["ArrowRight","ArrowDown","End"].includes(event.key);
        if (left || right) {
          event.preventDefault();
          pick(left ? 0 : 1);
        }
      });
      buttons.push(b);
    });
    choices.append(buttons[0],icon("arrow"),buttons[1]);
    const note = E("div","test-note");
    const snapshot = test.observation
      ? "Both test runs assume the same hypothetical v"+test.observation.version+
        " action snapshot for "+test.record+". Only its end version changes on a copy. The archive has no such snapshot. "
      : "This local rule test changed one field on a copy. ";
    note.append(icon("fork"),E("p","",snapshot+"No new Knolo receipt was issued. Downloads always use the recorded decision."));
    body.append(context,intro,choices,detail,note);
    if (test.observation) body.append(disclosure("Hypothetical observation","domain/probe-observation.json",
      JSON.stringify(test.observation,null,2)));
    pick(1);
  }
  function browse() {
    const body = panel("All cases");
    body.append(E("p","","Select a location to compare its two versions. The current version choice carries over."));
    const list = E("div","case-list");
    cases.forEach((s,i) => {
      const row = action(null,"case-row",() => {
        $("panel").close();
        selectCase(i,side);
        $("browse").focus({preventScroll:true});
      });
      attr(row,"aria-current",i === index);
      row.append(E("strong","",s.source),E("span","",s.surface),E("small","",s.topic),icon("right"));
      list.append(row);
    });
    body.append(list);
  }
  function compare() {
    const body = panel("Compare methods");
    const m = data.metrics;
    const plain = data.plainIndex;
    const includeControl = (methods,control) => [methods[0],methods[1],control,methods[2]];
    const both = includeControl(m.methods,plain.both);
    const later = includeControl(m.afterOnly,plain.afterOnly);
    const versions = new Set(cases.map(s => s.after.version));
    const laterName = versions.size === 1 ? "v"+cases[0].after.version : "Later version";
    body.append(E("p","","Archive only · "+m.scenarios+" synthetic cases · "+m.records+" source records · "+m.queries+" saved queries. Each test checks the outcome and target against an AI-authored reference. The separate action changes are outside this comparison."));
    const toggle = E("div","filters actions");
    attr(toggle,"role","group");
    attr(toggle,"aria-label","Score scope");
    const whole = action("Both versions","",() => show(both));
    const after = action(laterName+" only","",() => show(later));
    toggle.append(whole,after);
    const result = E("div","explain");
    attr(result,"aria-live","polite");
    function show(methods) {
      pressed(whole,methods === both);
      pressed(after,methods === later);
      const table = E("table","compare-table");
      const head = E("thead"), tr = E("tr");
      for (const name of ["Measure","Text only","Full scan","Python index","Knolo hits"]) {
        const cell = E("th","",name); cell.scope = "col"; tr.append(cell);
      }
      head.append(tr);
      const tbody = E("tbody");
      const ratio = (a,b) => b ? a+" / "+b : "Undefined";
      const rows = [
        ["Reference matches",x => ratio(x.correct,x.decisions)],
        ["Errors among reuses",x => ratio(x.wrongReuse,x.reused)],
        ["Missed stops",x => ratio(x.wrongReuse,x.unsafe)],
        ["Human review",x => x.human],
        ["Records inspected",x => x.inspected],
        ["Reference IDs available",x => ratio(x.available,x.required)],
        ["Reference IDs cited",x => ratio(x.supported,x.required)],
        ["Decisions with full receipt trace",x => ratio(x.traced,x.decisions)]
      ];
      for (const [name,measure] of rows) {
        const row = E("tr");
        const title = E("th","",name); title.scope = "row";
        row.append(title);
        for (const method of methods) row.append(E("td","",String(measure(method))));
        tbody.append(row);
      }
      table.append(head,tbody);
      const note = E("div","baseline");
      const equal = [both,later].every(rows => ["decisions","correct","inspected"].every(k => rows[2][k] === rows[3][k]));
      if (equal) {
        const summary = row => row.correct+"/"+row.decisions+" matches, "+row.inspected+" inspections";
        note.append(E("strong","","The plain Python index and Knolo tie on this catalog."),
          E("p","","Grouping records by control family reduces the review set equally. Knolo adds portable query receipts that let another reviewer trace the evidence."),
          E("p","score-line","Both versions · "+summary(plain.both)+"   |   "+laterName+" · "+summary(plain.afterOnly)));
      } else {
        note.append(E("strong","","Compare the Python index with the saved Knolo hits."),
          E("p","","The index groups the source records independently. Knolo adds portable query receipts."));
      }
      const links = cases.flatMap(s => methods === both ? [...s.before.required,...s.after.required] : s.after.required);
      result.replaceChildren(note,table,
        E("p","fine","The "+links.length+" reference links span "+new Set(links).size+" distinct records. They include history and reasons for rejection. A shorter explanation may also suffice."),
        E("p","fine","Errors among reuses count incorrect carries among all carries. Missed stops count them among cases that required a different decision."),
        E("p","fine","Inspections sum the records considered per decision before caching. They do not include the separate full-inventory check. No speed or production accuracy claim follows from these figures."));
    }
    body.append(toggle,result);
    show(both);
    body.append(E("h3","","How to read the comparison"));
    for (const method of both) body.append(E("h4","",method.label), E("p","",method.note));
    body.append(E("h4","","What was run"),E("p","",m.replay));
  }


  // @JOURNEY@

  function save() { showExport(item,decision,false); }
  function showExport(context,d,isChange) {
    const body = panel("Save decision",isChange ? "change-save" : "save");
    const preview = E("div","handoff");
    preview.append(E("span","fine",context.surface+" · v"+d.version+" · "+context.source+" · "+context.id),
      E("strong","",d.label+" · "+(d.target || "Target unset")));
    const payload = JSON.stringify(d.handoff,null,2)+"\n";
    const status = E("p"); status.id = "download-result"; attr(status,"role","status");
    const area = E("textarea"); area.readOnly = true; area.value = payload;
    area.spellcheck = false; attr(area,"autocomplete","off");
    attr(area,"aria-label","Decision JSON");
    const fallback = E("details","raw");
    fallback.append(E("summary","","View or copy the JSON"),area);
    const controls = E("div","actions");
    const download = action(null,"solid",() => {
      const link = E("a");
      let url;
      try {
        if (!("download" in link) || !URL.createObjectURL) throw new Error("Download unavailable");
        url = URL.createObjectURL(new Blob([payload],{type:"application/json;charset=utf-8"}));
        link.href = url; link.download = d.handoffFile;
        link.hidden = true; body.append(link);
        link.click();
        status.className = "";
        status.textContent = "Download requested. If your browser blocked it, use the JSON below.";
      } catch {
        status.className = "error";
        status.textContent = "Download unavailable. Save the JSON below as "+d.handoffFile+".";
        fallback.open = true;
      } finally {
        link.remove();
        if (url) setTimeout(() => URL.revokeObjectURL(url),30000);
      }
    });
    download.append(icon("save"),E("span","","Download JSON"));
    const select = action("Select JSON","light",() => {
      fallback.open = true;
      area.focus();
      area.select();
      status.className = "";
      status.textContent = "Use your system’s Copy command. Save the text as UTF-8.";
    });
    controls.append(download,select);
    const command = E("pre","command",d.handoffCommand);
    command.tabIndex = 0;
    const description = isChange
      ? "Only the selected synthetic test is exported. Draft edits stay out of this file. "+
        (context.evidence ? "The receipt covers the original records only." : "This local test has no query receipt.")
      : "This file contains the selected request, decision and evidence identifiers. It does not include the full archive.";
    const check = isChange ? "The verifier recomputes this saved test from the pack." :
      "The local verifier recomputes the decision against the archive.";
    body.append(preview,E("p","",description),
      controls,status,E("h3","","Check it independently"),
      E("p","","Save "+d.handoffFile+" beside index.html. From that folder, run the following command. Confirm that the case and version match what you intended to review."),
      command,E("h4","","What the check means"),
      E("p","",check+" It checks consistency. It cannot verify authorship or grant approval to publish."),fallback);
  }

  function start() {
    data = JSON.parse("@DATA@");
    cases = data.scenarios;
    requireData(data.schema === 1 && data.mode === "archive" && data.raw && Array.isArray(cases) &&
      cases.length > 0 && data.metrics.scenarios === cases.length);
    const first = cases.findIndex(s => s.id === "editor");
    requireData(first >= 0);
    for (const slot of document.querySelectorAll("[data-icon]")) slot.append(icon(slot.dataset.icon));
    put("notice",data.notice);
    put("case-count","All "+cases.length+" cases");
    cases.forEach((s,i) => {
      if (s.source !== cases[first].source || s.bucket !== cases[first].bucket) return;
      const button = action(null,"",() => selectCase(i,side));
      button.append(icon(s.id),E("span","",s.surface));
      attr(button,"aria-controls","decision");
      quick.push([i,button]);
      $("quick").append(button);
    });
    on($("prev"),() => selectCase((index+cases.length-1)%cases.length,side));
    on($("next"),() => selectCase((index+1)%cases.length,side));
    for (const k of ["before","after"]) on($(k),() => selectCase(index,k));
    on($("browse"),browse);
    on($("close"),() => $("panel").close());
    on($("compare"),compare);
    on($("results"),compare);
    on($("save"),save);
    on($("what-if"),whatIf);
    $("panel").addEventListener("close",() => {
      closeChangeDialog();
      if ($("panel").dataset.kind === "test" && !$("what-if").hidden) {
        $("what-if").focus({preventScroll:true});
      }
    });
    on($("inspect"),() => {showGroup("all"); showView("hits",true);});
    on($("proof"),() => showView("receipt",true));
    for (const k of ["hits","receipt"]) on($(k+"-view"),() => showView(k));
    on($("spot"),() => {
      showView("hits"); showGroup("all");
      const row = entries.get($("spot").dataset.hit);
      if (!row) {unavailable(); return;}
      row.open = true;
      focusAt(row.firstElementChild,"center");
    });
    on($("back"),() => focusAt($(side),"center"));
    $("review").hidden = false;
    $("problem").hidden = true;
    $("compare").disabled = false;
    selectCase(first,"after");
    if (!$("review").hidden) initChanges(first);
  }

  try { start(); } catch { unavailable("initialization"); }
})();
