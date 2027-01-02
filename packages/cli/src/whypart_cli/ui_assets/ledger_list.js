/* whypart UI — the lists a person works through: the Review queue, and the ledger's
 * side lists (orphaned, stale) that the Ask tab shows on request. Pairs are in conflicts.js.
 *
 * Live mode only. A decision in the queue is one line until someone opens it: with every
 * card open the page ran to twenty screens. The buttons here carry data-action, which
 * app.js handles wherever they are drawn.
 */
(function (global) {
  const R = global.WpRender;
  const esc = R.escapeHtml;

  function proposalActions(p) {
    const confirmLabel = p.supersedes ? "Confirm &amp; replace" : "Confirm";
    return (
      '<div class="actions">' +
      '<button type="button" class="primary" data-action="confirm" data-id="' +
      esc(p.id) +
      '">' +
      confirmLabel +
      "</button>" +
      '<button type="button" class="danger" data-action="reject" data-id="' +
      esc(p.id) +
      '">Reject</button></div>'
    );
  }

  function waitingBadge(d) {
    const label = global.WpNeeds.waitingLabel(d);
    return label ? ' <span class="badge waiting">' + esc(label) + "</span>" : "";
  }

  /** One line per pending decision, its Review button on the line; opening it shows the card. */
  function decisionRow(d) {
    return (
      '<details class="item-row"><summary><code>' +
      esc(d.id) +
      "</code>" +
      global.WpReasons.badges(d) +
      R.proposerBadge(d) +
      waitingBadge(d) +
      ' <span class="item-row-what">' +
      esc(global.WpNeeds.clip(d.context)) +
      "</span>" +
      global.WpReview.button(d) +
      '<span class="item-row-meta">' +
      (global.WpProvenance.lines(d)[0] || "") +
      "</span></summary>" +
      R.decisionItem(d, global.WpReview.actions(d)) +
      "</details>"
    );
  }

  /** Nothing recorded and nothing proposed: the app has only setup to offer. */
  function isEmpty(view) {
    return !(view.decisions || []).length && !(view.proposals || []).length;
  }

  /** The decisions a person is asked about, or the other pending ones, longest-waiting first. */
  function pending(view, keep) {
    return global.WpNeeds.oldestFirst((view.decisions || []).filter(keep));
  }

  /** What waits on a person at their review level: the number on the Review tab. */
  function waitingCount(view) {
    return pending(view, global.WpNeeds.needsReview).length + (view.proposals || []).length;
  }

  function isInForce(d) {
    return d.status !== "retired" && d.status !== "superseded";
  }

  function group(title, count, bodyHtml) {
    if (!count) return "";
    return "<h3>" + esc(title) + " (" + count + ")</h3>" + bodyHtml;
  }

  function card(title, bodyHtml) {
    return (
      '<section class="setup-card needs-card"><h2>' + esc(title) + "</h2>" + bodyHtml + "</section>"
    );
  }

  /** What is asked of the person: decisions with a reason at their level, and proposals. */
  function waitingHtml(view, unreviewedCount) {
    const waiting = pending(view, global.WpNeeds.needsReview);
    const proposals = view.proposals || [];
    const peersById = global.WpConflicts.peerMap(view);
    if (!waitingCount(view)) {
      if (!unreviewedCount) {
        return card(
          "Nothing is waiting on you",
          '<p class="hint">Every decision has been judged by a person, and there is no ' +
            "proposal to confirm.</p>"
        );
      }
      const are = unreviewedCount === 1 ? " decision is" : " decisions are";
      return card("Nothing needs you. " + unreviewedCount + are + " unreviewed.", "");
    }
    return card(
      "Waiting on you",
      '<p class="hint">Longest-waiting first. Review opens the whole decision; approving there says you read it ' +
        "and agree the reasoning should stand. Approving never changes your code.</p>" +
        group("Decisions to approve", waiting.length, waiting.map(decisionRow).join("")) +
        group(
          "Proposals to confirm",
          proposals.length,
          proposals
            .map(function (p) {
              return R.proposalItem(p, proposalActions(p), peersById[p.id] || []);
            })
            .join("")
        )
    );
  }

  /** Closed until asked for, and not counted: nobody has to get through these. */
  function unreviewedHtml(rows) {
    if (!rows.length) return "";
    return (
      '<details class="setup-card needs-card unreviewed-group"><summary>Unreviewed (' +
      rows.length +
      ")</summary>" +
      '<p class="hint">Nothing here is waiting on you. Each still guides your agent, marked as ' +
      "unreviewed, and you can review any of them.</p>" +
      rows.map(decisionRow).join("") +
      "</details>"
    );
  }

  /** Past their review date, whatever their verdict: the owner checks each still holds. */
  function dueHtml(view) {
    const due = (view.decisions || []).filter(function (d) {
      return d.review_due;
    });
    if (!due.length) return "";
    return card(
      "Review date passed (" + due.length + ")",
      '<p class="hint">Check each still holds. Move or remove the date with ' +
        "<code>whypart review-by</code>, or mark it No longer applies.</p>" +
        due.map(decisionRow).join("")
    );
  }

  /** The Review tab: the level, what waits at it, and the rest of the pending decisions. */
  function queueHtml(view) {
    if (isEmpty(view)) {
      return (
        global.WpLevel.html(view) +
        card(
          "Nothing to review yet",
          '<p class="hint">Decisions your agent records show up here for you to approve. ' +
            "The Overview tab shows how to record the first one.</p>"
        )
      );
    }
    const unreviewed = pending(view, global.WpNeeds.isUnreviewed);
    return global.WpLevel.html(view) + waitingHtml(view, unreviewed.length) + dueHtml(view) + unreviewedHtml(unreviewed);
  }

  function decisionsById(view) {
    const byId = {};
    (view.decisions || []).forEach(function (d) {
      byId[d.id] = d;
    });
    return byId;
  }

  /** Retire sits on the card: the decision's code is gone, and a person says whether it still stands. */
  function orphanHtml(view) {
    const byId = decisionsById(view);
    return (view.orphaned || [])
      .map(function (o) {
        const d = byId[o.decision_id];
        return R.orphanItem(o, byId, d ? global.WpReview.actions(d) : "");
      })
      .join("");
  }

  /** The side lists, by the Ask tab's filter value. Each: what it holds and how to draw it. */
  const SIDE_LISTS = {
    orphaned: {
      label: "Orphaned",
      hint: "The code these decisions point at is gone or moved. Mark any that no longer hold with No longer applies; decisions on nearby code are listed as possible replacements.",
      count: function (view) {
        return (view.orphaned || []).length;
      },
      html: function (view) {
        return orphanHtml(view);
      },
    },
    stale: {
      label: "Stale and watchers",
      hint: "An assumption these depended on no longer holds. Worth re-deciding.",
      count: function (view) {
        return (view.stale || []).length + (view.watchers || []).length;
      },
      html: function (view) {
        // Wrapped, not passed bare: map would hand decisionItem its index as actionsHtml.
        const stale = (view.stale || []).map(function (d) {
          return R.decisionItem(d);
        });
        return stale.join("") + (view.watchers || []).map(R.watcherItem).join("");
      },
    },
  };

  /** [{key, label, count}] for the side lists that hold something. */
  function sideLists(view) {
    return Object.keys(SIDE_LISTS)
      .map(function (key) {
        return { key: key, label: SIDE_LISTS[key].label, count: SIDE_LISTS[key].count(view) };
      })
      .filter(function (list) {
        return list.count > 0;
      });
  }

  function sideListHtml(view, key) {
    const list = SIDE_LISTS[key];
    return '<p class="hint">' + esc(list.hint) + "</p>" + list.html(view);
  }

  global.WpLedger = {
    isEmpty: isEmpty,
    isInForce: isInForce,
    waitingCount: waitingCount,
    queueHtml: queueHtml,
    sideLists: sideLists,
    sideListHtml: sideListHtml,
  };
})(window);
