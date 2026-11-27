/* ReasonLedger Review — the dialog a person approves or retires a decision from.
 *
 * Live mode only. A verdict (approve, retire, supersede) is given with the whole record in view: context, choice,
 * assumptions, rejected alternatives, the code it explains, and who recorded it when. The
 * name it will be recorded under is shown beside the button and comes from the server
 * (the checkout's git identity); nothing typed here can change it. The buttons that open it
 * are built here too, and bound by app.js through their data-action.
 */
(function (global) {
  const R = global.RLRender;
  const esc = R.escapeHtml;
  const MODES = {
    approve: {
      title: "Review decision",
      verb: "Approve reasoning",
      acting: "Approving as",
      buttonClass: "primary",
      note:
        "Approving says you read this and agree the reasoning should stand. It only updates the record: " +
        "your code is not changed, merged or reverted.",
    },
    retire: {
      title: "Mark decision as no longer applying",
      verb: "No longer applies",
      acting: "Recording as",
      buttonClass: "danger",
      impact: true,
      note:
        "This only updates the record: it stays as history, with its approval, and stops counting as guidance. " +
        "Your code is not changed or reverted. If the code should change too, do that separately.",
      reason: "Why does it no longer apply? (recorded with the decision)",
    },
    supersede: {
      title: "Supersede decision",
      verb: "Supersede",
      acting: "Superseding as",
      buttonClass: "danger",
      note:
        "Superseding keeps this record and its approval as history, and points readers to the decision that stands. " +
        "Your code is not changed.",
      reason: "Why does the other decision stand? (recorded with this one)",
    },
  };

  function decisionButton(d, action, label, kind) {
    return (
      '<button type="button" class="' +
      kind +
      '" data-action="' +
      action +
      '" data-id="' +
      esc(d.id) +
      '">' +
      label +
      "</button>"
    );
  }

  /** Only a pending record is waiting on a person; any other verdict is already evidence. */
  function reviewAction(d) {
    if (!global.RLNeeds.isPending(d)) return "";
    return decisionButton(d, "approve", "Review", "primary");
  }

  /** A decision still in force can be retired whatever its verdict: approval is not forever. */
  function actions(d) {
    if (d.status === "retired" || d.status === "superseded") return "";
    const retire = decisionButton(d, "retire", "No longer applies", "secondary");
    return '<div class="actions">' + reviewAction(d) + retire + "</div>";
  }

  function findButton(d, kind, label, look) {
    return (
      '<button type="button" class="' + look + '" data-review-id="' + esc(d.id) +
      '" data-review-kind="' + kind + '">' + label + "</button>"
    );
  }

  /** Review or retire from a search hit; browse.js handles the click, as its results are redrawn per key. */
  function findAction(d) {
    if (d.status === "retired" || d.status === "superseded") return "";
    const review = global.RLNeeds.isPending(d) ? findButton(d, "approve", "Review", "primary") : "";
    return '<div class="actions">' + review + findButton(d, "retire", "No longer applies", "secondary") + "</div>";
  }

  function lociHtml(d) {
    const loci = d.justifies || [];
    if (!loci.length) return '<p class="item-meta">Explains no code location.</p>';
    return (
      '<p class="item-notes-title">Code it explains</p><ul class="item-notes">' +
      loci
        .map(function (locus) {
          return "<li><code>" + esc(locus) + "</code></li>";
        })
        .join("") +
      "</ul>"
    );
  }

  function codeList(loci) {
    return "<ul>" + loci.map(function (l) { return "<li><code>" + esc(l) + "</code></li>"; }).join("") + "</ul>";
  }

  /** What marking a decision as no longer applying leaves behind, from GET /api/impact. */
  function impactHtml(data) {
    const loci = data.loci || [];
    if (!loci.length) return "<p>This decision names no code, so nothing is left without an explanation.</p>";
    const bare = loci.filter(function (l) { return l.left_unexplained; });
    const kept = loci.filter(function (l) { return l.covered_by.length; });
    const gone = loci.filter(function (l) { return !l.file_exists; });
    let html = "";
    if (bare.length) {
      html +=
        "<p><strong>" + bare.length + (bare.length === 1 ? " place" : " places") +
        " would have no decision in force explaining " + (bare.length === 1 ? "it" : "them") + ":</strong></p>" +
        codeList(bare.map(function (l) { return l.locus; })) +
        "<p>Your code is not changed. If it should change too, do that separately.</p>";
    } else {
      html += "<p>Every place this explains still has another decision in force behind it.</p>";
    }
    if (kept.length) {
      html +=
        "<p>Still explained by others:</p><ul>" +
        kept.map(function (l) {
          return "<li><code>" + esc(l.locus) + "</code>: " + l.covered_by.map(esc).join(", ") + "</li>";
        }).join("") + "</ul>";
    }
    if (gone.length) {
      html += "<p>No longer in the repo, so nothing to explain: " + gone.map(function (l) { return esc(l.locus); }).join(", ") + ".</p>";
    }
    return html;
  }

  /** The line kept on the page after the verdict: what it left unexplained, and that code was untouched. */
  function impactNote(id, data) {
    const left = data.left_unexplained || 0;
    return (
      "Marked " + id + " as no longer applying. " +
      (left ? left + (left === 1 ? " place now has" : " places now have") + " no decision in force explaining " + (left === 1 ? "it" : "them") + "; " : "") +
      "your code was not changed."
    );
  }

  function actingHtml(mode, identity) {
    if (!identity.name) return '<p class="review-acting error">' + esc(identity.hint) + "</p>";
    return (
      '<p class="review-acting">' +
      esc(mode.acting) +
      " <strong>" +
      esc(identity.name) +
      "</strong> — your git identity for this checkout.</p>"
    );
  }

  /** A mode that takes a decision out of force asks why; the answer is stored with it. */
  function reasonHtml(mode, successor) {
    if (!mode.reason) return "";
    const stands = successor
      ? '<p class="review-acting">Stands in its place: <code>' + esc(successor) + "</code></p>"
      : "";
    return (
      stands +
      '<label class="review-reason" for="review-reason">' +
      esc(mode.reason) +
      "</label>" +
      '<textarea id="review-reason" rows="3" required></textarea>'
    );
  }

  function bodyHtml(d, mode, successor, identity) {
    return (
      '<h2 id="review-title">' +
      esc(mode.title) +
      '</h2><div class="review-record">' +
      R.decisionItem(d, "") +
      lociHtml(d) +
      "</div>" +
      (mode.impact ? '<div class="review-impact" id="review-impact" aria-live="polite"><p class="muted">Checking what this leaves without an explanation…</p></div>' : "") +
      '<p class="hint">' +
      esc(mode.note) +
      "</p>" +
      reasonHtml(mode, successor) +
      actingHtml(mode, identity) +
      '<p class="error" id="review-error" role="alert" hidden></p>' +
      '<div class="actions"><button type="button" class="' +
      mode.buttonClass +
      '" id="review-go"' +
      (identity.name ? "" : " disabled") +
      ">" +
      esc(mode.verb) +
      '</button><button type="button" class="secondary" id="review-cancel">Cancel</button></div>'
    );
  }

  /** `ctx` is {identity, request(path, options), done(), successor?} from app.js. */
  function open(d, kind, ctx) {
    const mode = MODES[kind];
    const stale = document.querySelector("dialog.review-dialog");
    if (stale) stale.remove();
    const dialog = document.createElement("dialog");
    dialog.className = "review-dialog";
    dialog.setAttribute("aria-labelledby", "review-title");
    dialog.innerHTML = bodyHtml(d, mode, ctx.successor, ctx.identity);
    // The card is a copy: the page already owns this record's anchor, and here every
    // part of the reasoning is open rather than one click away.
    dialog.querySelector(".item").removeAttribute("id");
    dialog.querySelectorAll("details").forEach(function (details) {
      details.open = true;
    });
    const failed = dialog.querySelector("#review-error");
    let note = "";
    const impactBox = dialog.querySelector("#review-impact");
    if (impactBox) {
      ctx
        .request("/api/impact?id=" + encodeURIComponent(d.id))
        .then(function (data) {
          impactBox.innerHTML = impactHtml(data);
          note = impactNote(d.id, data);
        })
        .catch(function () {
          impactBox.innerHTML = '<p class="muted">Could not work out what this leaves unexplained. Your code is not changed either way.</p>';
        });
    }
    const reason = dialog.querySelector("#review-reason");
    dialog.addEventListener("close", function () {
      dialog.remove();
    });
    dialog.querySelector("#review-cancel").addEventListener("click", function () {
      dialog.close();
    });
    dialog.querySelector("#review-go").addEventListener("click", async function () {
      if (reason && !reason.value.trim()) {
        reason.focus();
        return;
      }
      try {
        await ctx.request("/api/decisions/" + encodeURIComponent(d.id) + "/" + kind, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(reason ? { reason: reason.value.trim(), successor: ctx.successor } : {}),
        });
        dialog.close();
        await ctx.done(note);
      } catch (err) {
        failed.textContent = err.message || String(err);
        failed.hidden = false;
      }
    });
    document.body.appendChild(dialog);
    dialog.showModal();
  }

  global.RLReview = { open: open, actions: actions, button: reviewAction, findAction: findAction };
})(window);
