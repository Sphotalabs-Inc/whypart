/* whypart UI — why a decision is flagged for review, as badges and as words.
 *
 * Pure, like render.js: the static export inlines it too. The sentences come from the server,
 * so this page words a reason exactly as `whypart status` does.
 */
(function (global) {
  const LABELS = {
    policy_unreadable: "policy unreadable",
    replaces: "replaces",
    policy_path: "your rule",
    sensitive_path: "sensitive path",
    conflict: "conflict",
    built_on: "built on",
  };

  function reasons(d) {
    return d.review_reasons || [];
  }

  /** One short badge per kind of reason, for a line that has room for no more. */
  function badges(d) {
    const esc = global.WpRender.escapeHtml;
    const seen = {};
    const due = d.review_due ? ' <span class="badge reason-badge">review date passed</span>' : "";
    return due + reasons(d)
      .map(function (r) {
        if (seen[r.kind]) return "";
        seen[r.kind] = true;
        return (
          ' <span class="badge reason-badge" title="' + esc(r.text) + '">' +
          esc(LABELS[r.kind] || r.kind) +
          "</span>"
        );
      })
      .join("");
  }

  /** Every reason in full, on the card: a tooltip is no use from a keyboard. */
  function detail(d) {
    const list = reasons(d);
    if (!list.length) return "";
    const esc = global.WpRender.escapeHtml;
    return (
      '<p class="item-flags"><strong>Flagged:</strong> ' +
      list
        .map(function (r) {
          return esc(r.text);
        })
        .join("; ") +
      "</p>"
    );
  }

  global.WpReasons = { badges: badges, detail: detail };
})(window);
