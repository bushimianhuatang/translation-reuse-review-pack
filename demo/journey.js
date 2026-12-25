// Navigation describes saved inputs. Only the checked Python results supply
  // the two outcomes, their targets, approved records and verification data.
  const routes = [
    {name:"Load", icon:"load", steps:[
      ["load-stale","Note only","See the correction"],
      ["load-rescoped","Meaning + approval","Try a wording edit"]
    ]},
    {name:"Remove", icon:"remove", steps:[
      ["remove-stale","Note only","See the new unit"],
      ["remove-rescoped","Meaning only","Try a wording edit"]
    ]},
    {name:"Wording only", icon:"editor", steps:[
      ["polish-held","Edited","See exact confirmation"],
      ["polish-cleared","Confirmed","See the next edit"],
      ["polish-stale","Edited again","Try Knolo + draft"]
    ]},
    {name:"Knolo + draft", icon:"receipt", steps:[
      ["bulletin-draft","Saved decision","See original decision"]
    ]}
  ];
  const readerAids = new Map([...meanings,["载入方案","Load a plan"],["施加荷载","Apply a load"],
    ["删除 {n} 个文件","Delete {n} files"],["保存","Save"]]);
  const outcomes = {keep:"Keep",replace:"Replace",review:"Review",block:"Block"};
  const keyPair = action => action.scope+" / "+action.effect;
  let changeRows, current, routeIndex, stepIndex, bulletinIndex, draftField;
  const canTryNote = s => s.id === "polish-cleared" && !!s.confirmation && !!s.decision.guard.confirmation;

  function initChanges(first) {
    const source = data.changes;
    requireData(source.schema === 1 && Array.isArray(source.scenarios) && data.changeSources.cards &&
      data.changeSources.variants && data.changeSources.reviews);
    changeRows = new Map(source.scenarios.map(s => [s.id,s]));
    const keys = routes.flatMap(r => r.steps.map(step => step[0]));
    requireData(source.scenarios.length === keys.length && keys.every(id => changeRows.has(id)));
    bulletinIndex = cases.findIndex(s => s.id === "bulletin");
    requireData(bulletinIndex >= 0);
    for (const s of changeRows.values()) {
      const d = s.decision, a = s.legacy, v = s.version;
      const source = data.changeSources, variant = source.variants[s.id];
      requireData(s.from < v && s.before.note && s.after.note && s.old && s.question &&
        s.records.length && d.guard.status && d.guard.history && d.guard.pair && d.reason && d.next && s.explanation &&
        variant.id === s.id && variant.request === s.handoff.request.id &&
        source.observations[s.id].version === s.from && source.observations[s.id].card.note === s.before.note &&
        d.support.every(id => s.records.some(r => r.id === id)) &&
        [a,d].every(result => Object.hasOwn(outcomes,result.outcome) &&
          (result.target === null || typeof result.target === "string")) &&
        s.handoff.case === s.id && s.handoff.request.version === v && d.version === v &&
        s.handoff.outcome === d.outcome && s.handoff.target === d.target &&
        ["before","after"].every(which => ["id","note","scope","effect"].every(k =>
          d.guard[which][k] === s[which][k] && s.handoff.guard[which][k] === s[which][k])) &&
        s.handoff.guard.pair === d.guard.pair && s.handoff.guard.confirmation === d.guard.confirmation &&
        s.handoffFile === "change-"+s.id+"-v"+v+".json" &&
        s.handoffCommand === "python -B domain/changes.py verify-handoff "+s.handoffFile+" --case "+s.id+" --version "+v);
      if (s.id === "bulletin-draft") {
        const q = cases[bulletinIndex].evidence;
        requireData(s.mode === "archive+draft" && s.evidence && q.count === s.records.length &&
          ["bucket","query","receipt","verify","cite","bundle"].every(k => s.evidence[k] === q[k]) &&
          s.records.every(r => data.raw[q.bucket].sources[r.id]));
      } else {
        requireData(s.mode === "local" && s.evidence === null && s.handoff.evidence === null &&
          s.handoff.pin === null && s.records.every(r =>
            r.id === variant.term?.id || r.id === variant.update?.id || source.cards[r.id]));
      }
      if (s.confirmation) {
        const entry = source.reviews[variant.request];
        requireData(entry.state === s.confirmation.status && entry.reason === s.confirmation.reason &&
          (!d.guard.confirmation || d.guard.pair === entry.pair));
      } else requireData(!d.guard.confirmation);
    }
    requireData(canTryNote(changeRows.get("polish-cleared")));
    const count = cases.length+" archive cases";
    put("desk-count","· "+count);
    attr($("desk"),"aria-label","Editing desk · "+count);
    put("change-notice","These "+source.scenarios.length+" comparisons use fictional inputs. Only Knolo + draft uses retrieved records here. Editing desk opens "+count+" backed by "+data.metrics.queries+" saved queries.");
    routes.forEach((r,n) => {
      const b = action(null,"",() => pickChange(n,0));
      b.append(icon(r.icon),E("span","",r.name));
      attr(b,"aria-controls","change-view");
      $("journeys").append(b);
    });
    arrowKeys($("journeys"));
    arrowKeys($("stages"));
    arrowKeys($("quick"));
    arrowKeys($("release-switch"),true);
    on($("desk"),() => showArchive(first));
    on($("to-changes"),() => {
      $("changes").hidden = false;
      $("archive-view").hidden = $("to-changes").hidden = true;
      $("offline").hidden = false;
      pickChange(routeIndex,stepIndex);
      focusAt($("changes-title"));
    });
    on($("advance"),() => {
      if (current.evidence) { showArchive(bulletinIndex); return; }
      if (stepIndex+1 < routes[routeIndex].steps.length) {
        pickChange(routeIndex,stepIndex+1);
        focusAt($("stages").children[stepIndex],"nearest");
        $("from-note").scrollIntoView({block:"nearest"});
      } else {
        pickChange(routeIndex < 2 ? 2 : 3,0);
        focusAt($("journeys").children[routeIndex]);
      }
    });
    on($("trace"),() => {
      if (current.evidence) {
        const q = cases[bulletinIndex].evidence;
        try {
          const block = receiptBlock(q,data.raw[q.bucket],true);
          panel("Receipt & cite","trace").append(block);
        } catch { unavailable("draft evidence"); }
      } else {
        pickChange(3,0);
        focusAt($("journeys").children[3]);
      }
    });
    on($("history"),showHistory);
    on($("try-note"),tryNote);
    on($("change-save"),() => {
      const s = current, d = s.decision;
      showExport(s,{version:s.version,label:d.label || outcomes[d.outcome],target:d.target,
        handoff:s.handoff,handoffFile:s.handoffFile,handoffCommand:s.handoffCommand},true);
    });
    $("archive-view").hidden = true;
    pickChange(0,0);
  }

  function showArchive(i) {
    $("changes").hidden = $("offline").hidden = true;
    $("archive-view").hidden = $("to-changes").hidden = false;
    put("change-return",current.evidence ? "Back to draft" : "Action changes");
    selectCase(i,"after");
    if (!$("review").hidden) focusAt($("archive-title"));
  }
  // Native buttons work with Tab, Space and Enter. Arrows also move between
  // adjacent choices without stealing focus from the rest of the document.
  function arrowKeys(host,vertical = false) {
    host.addEventListener("keydown",event => {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      const buttons = [...host.children], n = buttons.indexOf(event.target);
      if (n < 0 || buttons.length < 2) return;
      const stop = buttons.length-1;
      const next = {ArrowLeft:n ? n-1 : stop,ArrowRight:n === stop ? 0 : n+1,Home:0,End:stop};
      if (vertical) { next.ArrowUp = next.ArrowLeft; next.ArrowDown = next.ArrowRight; }
      if (!Object.hasOwn(next,event.key)) return;
      event.preventDefault();
      const button = buttons[next[event.key]];
      button.click();
      button.focus({preventScroll:true});
    });
  }

  // Highlight a changed phrase while preserving the exact original whitespace.
  // This visual aid never decides whether two descriptions are equivalent.
  function noteDiff(before,after) {
    const a = before.split(/(\s+)/), b = after.split(/(\s+)/);
    let start = 0, end = 0;
    const limit = Math.min(a.length,b.length);
    while (start < limit && a[start] === b[start]) start++;
    while (start+end < limit && a[a.length-end-1] === b[b.length-end-1]) end++;
    for (const [id,words] of [["from-note",a],["to-note",b]]) {
      $(id).replaceChildren(E("span","",words.slice(0,start).join("")),
        E("mark","",words.slice(start,words.length-end).join("")),
        E("span","",words.slice(words.length-end).join("")));
    }
  }
  function translation(text,locale) {
    const box = E("span","translation");
    if (text === null) {
      box.append(E("strong","empty","No label selected"));
      return box;
    }
    const word = E("strong","",text); word.lang = locale;
    box.append(word);
    if (locale === "zh-CN" && readerAids.has(text)) box.append(E("small","",readerAids.get(text)));
    return box;
  }
  function resultColumn(label,d,locale) {
    const col = E("div","result-col");
    const key = E("h3","",null);
    key.append(icon(d.outcome),E("span","",outcomes[d.outcome]));
    col.append(E("span","fine",label),key,translation(d.target,locale));
    return col;
  }

  function pickChange(route,step) {
    try {
      const path = routes[route], [id,,actionName] = path.steps[step];
      const s = changeRows.get(id), d = s.decision;
      const stages = $("stages");
      if (routeIndex !== route) {
        stages.replaceChildren();
        if (path.steps.length > 1) {
          path.steps.forEach((entry,i) => {
            const b = action(null,"",() => pickChange(route,i));
            b.append(E("span","step-count",String(i+1)),E("span","",entry[1]));
            attr(b,"aria-controls","ruling");
            stages.append(b);
          });
        } else {
          const archived = cases[bulletinIndex].after;
          stages.append(tag(path.steps[0][1]+" · v"+archived.version+" · "+outcomes[archived.outcome]+
            (archived.target ? " “"+archived.target+"”" : ""),"used"));
        }
      }
      routeIndex = route; stepIndex = step; current = s;
      [...$("journeys").children].forEach((b,i) => pressed(b,i === route));
      if (path.steps.length > 1) [...stages.children].forEach((b,i) => pressed(b,i === step));
      put("change-question",s.id === "load-stale" ? s.title : s.question);
      put("change-origin",s.evidence ? "Knolo archive + local draft" : "Local simulation");
      put("change-surface",s.surface);
      put("change-source",s.source);
      $("change-old").replaceChildren(translation(s.old,s.locale));
      illustration(path.icon,"change-drawing");
      put("change-locale","EN → "+s.locale);
      put("from-version","v"+s.from);
      put("to-version","v"+s.version+(s.evidence ? " draft" : ""));
      noteDiff(s.before.note,s.after.note);
      const same = s.before.scope === s.after.scope && s.before.effect === s.after.effect;
      put("meaning-state",same ? "Scope and effect unchanged" : "Updated scope or effect");
      put("meaning",same ? keyPair(s.before) : keyPair(s.before)+" → "+keyPair(s.after));
      $("change-result").dataset.outcome = d.outcome;
      $("ruling").replaceChildren(resultColumn("Earlier rule",s.legacy,s.locale),
        icon("arrow"),resultColumn("Current check",d,s.locale));
      put("finding",s.explanation);
      put("guidance",d.guard.status === "description-changed"
        ? "A changed note pauses reuse. Confirm that the action is unchanged or update it and obtain a new term approval."
        : d.next);
      if (s.confirmation && !d.guard.confirmation) {
        const confirmed = changeRows.get("polish-cleared").after.note;
        put("guidance","Previously confirmed wording · “"+confirmed+"”");
      }
      $("try-note").hidden = !canTryNote(s);
      put("advance-label",actionName);
      put("change-origin-note",s.evidence
        ? "Knolo retrieved "+s.records.length+" original records for “"+s.evidence.query+"”. The new note and both judgments are local. The receipt covers only the originals."
        : "Switch between saved local tests. In the archive, Knolo retrieved the records. Local rules check whether each approval still applies.");
      put("trace-label",s.evidence ? "Receipt & cite" : "See Knolo + draft");
      const trace = $("trace");
      if (s.evidence) {
        attr(trace,"aria-haspopup","dialog"); attr(trace,"aria-controls","panel");
      } else {
        attr(trace,"aria-haspopup","false"); attr(trace,"aria-controls","change-view");
      }
      attr($("advance"),"aria-controls",s.evidence ? "archive-view" : "change-view");
      put("live",s.title+" Previous label, "+s.old+". "+s.after.note+" Earlier rule, "+outcomes[s.legacy.outcome]+
        ". Current check, "+outcomes[d.outcome]+". "+(d.target || "No label selected.")+" "+s.explanation);
    } catch { unavailable("action change"); }
  }

  function showHistory() {
    const s = current, d = s.decision, guard = d.guard;
    const body = panel("Source & history","history");
    const label = s.surface+" · "+s.source+" · v"+s.from+" → v"+s.version;
    body.append(E("p","caps",label),E("h3","","Earlier rule · "+outcomes[s.legacy.outcome]),
      E("p","",s.legacy.reason),E("h3","","Current check · "+outcomes[d.outcome]),
      E("p","",d.reason),E("h3","","Next step"),E("p","",d.next));
    if (s.confirmation) body.append(E("h3","",guard.confirmation ? "Synthetic confirmation matched" : "Synthetic confirmation did not match"),
      E("p","",s.confirmation.reason),E("p","fine","No person approved this example."));
    const terms = s.records.filter(r => r.kind === "term" && d.support.includes(r.id));
    if (terms.length) {
      body.append(E("h3","","Cited terms"),facts(terms.map(r => [r.id,
        r.target+" · "+r.status+" · "+span(r)+" · "+keyPair(r)])));
    }
    body.append(E("h3","","Action history"),
      facts([["v"+s.from+" · "+s.before.id,s.before.note+" ("+keyPair(s.before)+")"],
        ["v"+s.version+" · "+s.after.id+(s.evidence ? " · draft" : ""),s.after.note+" ("+keyPair(s.after)+")"]]));
    body.append(disclosure("Original v"+s.from+" observation",s.evidence ? "domain/history.json" : "domain/work/history.json",
      JSON.stringify(data.changeSources.observations[s.id],null,2)));
    const more = E("details","raw");
    more.append(E("summary","","Check the history and confirmation fingerprints"),
      facts([["Check",guard.status,true],["History",guard.history || "Unavailable",true],
        ["Version pair",guard.pair || "Unavailable",true],["Review register",guard.register || "None",true],
        ["Accepted confirmation",guard.confirmation || "None",true],
        ["Cited IDs",d.support.join(", ") || "None",true]]));
    const sources = data.changeSources, variant = sources.variants[s.id];
    body.append(more);
    if (s.confirmation) {
      const entry = sources.reviews[variant.request];
      body.append(disclosure("Original synthetic review","domain/work/confirmed.json · "+entry.request,JSON.stringify(entry,null,2)));
    }
    body.append(disclosure(s.evidence ? "Proposed note" : "Test inputs","domain/work/variants.json · "+s.id,JSON.stringify(variant,null,2)));
    body.append(E("h3","",s.evidence ? "Original Knolo hits" : "Local records in this test"),
      E("p","fine",s.evidence ? "These records come from the saved query. The proposed description above is separate." :
        "Open a record to read its fields. Approval depends on the action and version."));
    const rejected = new Map((d.rejected || []).map(r => [r.id,r.reason]));
    const score = r => 2*Number(d.support.includes(r.id))+Number(r.kind === "term");
    const sorted = [...s.records].sort((a,b) => score(b)-score(a));
    for (const r of sorted) {
      const altered = r.id === variant.term?.id || r.id === variant.update?.id;
      const original = s.evidence ? data.raw[s.evidence.bucket].sources[r.id] :
        altered ? JSON.stringify(r,null,2) : sources.cards[r.id];
      const head = r.kind === "term" ? r.target+" · "+r.status : r.note;
      const file = s.evidence ? "domain/records/"+r.id+".md" :
        altered ? "domain/work/variants.json · "+s.id+" · "+r.id : "domain/work/cards/"+r.id+".md";
      const entry = disclosure(r.id+" · "+span(r)+" · "+head,file,original);
      if (rejected.has(r.id)) entry.append(E("p","excluded",rejected.get(r.id)));
      body.append(entry);
    }
  }

  // This check has a single input. It never feeds into a decision, an export
  // or the receipt. All other fields of the saved test stay fixed.
  function tryNote() {
    if (!canTryNote(current)) return;
    const original = current.after.note;
    const body = panel("Try changing the note","try-note");
    const label = E("label","draft-label","Your draft");
    const area = E("textarea");
    area.id = "draft-note"; draftField = area; area.value = original;
    area.spellcheck = false;
    attr(label,"for",area.id); attr(area,"autocomplete","off");
    attr(area,"autocorrect","off"); attr(area,"autocapitalize","off");
    attr(area,"aria-describedby","draft-boundary");
    const boundary = E("p","fine","Exact text comparison only. This does not validate input, rerun the rules, issue a receipt or grant approval. Your edit is discarded on close and never exported.");
    boundary.id = "draft-boundary";
    const status = E("div","draft-status"); attr(status,"role","status"); attr(status,"aria-atomic","true");
    function update() {
      const matches = area.value === original;
      status.dataset.match = String(matches);
      status.replaceChildren(icon(matches ? "keep" : "review"),
        E("strong","",matches ? "Exact match to the confirmed note" : "The confirmation no longer matches"));
    }
    area.addEventListener("input",update);
    const reset = action("Restore original","light",() => { area.value = original; update(); area.focus(); });
    body.append(E("p","","Change a single character or add a space. The synthetic confirmation is tied to this exact wording."),
      E("h3","","Confirmed note"),E("p","original-note",original),label,area,status,reset,boundary);
    update(); area.focus();
  }
  function closeChangeDialog() {
    const kind = $("panel").dataset.kind;
    if (draftField) {
      draftField.value = "";
      draftField = null;
      $("panel-body").replaceChildren();
    }
    if (["history","trace","try-note","change-save","save"].includes(kind)) $(kind).focus({preventScroll:true});
  }
