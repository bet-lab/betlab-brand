// Shoelace 2.20's radio group answers Space by re-selecting the checked button, so a keyboard user who tabs to
// another button of a button group cannot pick it. Pick the focused button on Space or Enter before the group's own
// handler sees the key (a capturing listener on the host runs first).
export function selectFocusedOnKey(group) {
  group.addEventListener("keydown", (event) => {
    if (event.key !== " " && event.key !== "Enter") return;
    const button = event.composedPath().find((node) => node.tagName === "SL-RADIO-BUTTON");
    if (!button || button.disabled || button.checked) return;
    event.preventDefault();
    event.stopPropagation();
    button.click();
  }, { capture: true });
}
