/* whypart UI — the review level: how much of the pending work a person is asked about.
 *
 * Live mode only. The levels and what each asks come with the view, so the words match the
 * command line's. Choosing one saves it for this checkout through the shared request.
 */
(function (global) {
  /** Saves run one at a time, so the last choice made is the one stored and drawn. */
  let saving = Promise.resolve();

  function option(view, level) {
    const esc = global.WpRender.escapeHtml;
    return (
      '<label class="level-option"><input type="radio" name="review-level" value="' +
      esc(level) +
      '"' +
      (level === view.review_level ? " checked" : "") +
      "><span><strong>" +
      esc(level) +
      "</strong>: " +
      esc(view.review_levels[level]) +
      "</span></label>"
    );
  }

  function html(view) {
    const esc = global.WpRender.escapeHtml;
    const warnings = (view.review_warnings || [])
      .map(function (warning) {
        return '<p class="level-warning" role="alert">' + esc(warning) + "</p>";
      })
      .join("");
    return (
      '<div class="level-block">' +
      warnings +
      '<fieldset class="level-picker"><legend>Review level: how much you are asked</legend>' +
      Object.keys(view.review_levels || {})
        .map(function (level) {
          return option(view, level);
        })
        .join("") +
      '<p class="hint">Saved for you, on this machine. Every decision stays pending until a ' +
      "person judges it, whichever you pick.</p></fieldset></div>"
    );
  }

  /** The chosen radio, to hand focus back to after a redraw. */
  function selected(container) {
    return container.querySelector('input[name="review-level"]:checked');
  }

  /** `ctx` is {request(path, options), done(level)} from app.js. */
  function mount(container, ctx) {
    container.querySelectorAll('input[name="review-level"]').forEach(function (input) {
      input.addEventListener("change", function () {
        const level = input.value;
        saving = saving
          .then(async function () {
            await ctx.request("/api/review-level", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ level: level }),
            });
            await ctx.done(level);
          })
          .catch(function (err) {
            window.alert(err.message || String(err));
          });
      });
    });
  }

  global.WpLevel = { html: html, mount: mount, selected: selected };
})(window);
