/* motion.js - whether the page may move (spec 09). The browser's reduced-motion preference decides, and the header "Motion"
 * toggle overrides it for the session. Pure: no DOM; main.js feeds it the preference and the clicks. */
export function createMotion(prefersReduced, onChange) {
  var pref = !!prefersReduced, override = null;        // override: null (follow the preference), true (motion on) or false (motion off)
  function reduced() { return override === null ? pref : !override; }
  function changed(before) { if (before !== reduced() && onChange) onChange(reduced()); }
  return {
    reduced: reduced,
    setPreference: function (v) { var b = reduced(); pref = !!v; changed(b); },
    toggle: function () { var b = reduced(); override = b; changed(b); return !reduced(); },   // flips what is shown now; returns motion on
    override: function () { return override; }
  };
}
