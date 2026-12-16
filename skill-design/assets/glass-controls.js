const alphaToken = "--design-glass-alpha";
let instance = 0;

function luminance(rgb) {
  const [r, g, b] = rgb.map(byte => {
    const c = byte / 255;
    return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
  });
  return .2126 * r + .7152 * g + .0722 * b;
}

// Bound both standard text roles against both glass surfaces. A local override,
// accent or extra layer still needs to be checked on the actual component.
function transparencyLimit(root) {
  const style = getComputedStyle(root);
  const colors = ["text", "text-muted", "surface-raised", "surface-overlay"]
    .map(name => style.getPropertyValue("--design-" + name).trim());
  if (!colors.every(value => /^#[0-9a-f]{6}$/i.test(value))) return null;
  const rgb = colors.map(value => value.slice(1).match(/../g).map(pair => parseInt(pair, 16)));
  const text = rgb.slice(0, 2).map(luminance);
  const surfaces = rgb.slice(2);
  for (let percent = 40; percent > 0; percent--) {
    // Round outwards to include 8-bit compositing over black through white.
    const alpha = Math.floor((100 - percent) * 255 / 100) / 255;
    const safe = surfaces.every(base => {
      const low = luminance(base.map(c => Math.floor(c * alpha)));
      const high = luminance(base.map(c => Math.ceil(c * alpha + 255 * (1 - alpha))));
      return text.every(t => (low + .05) / (t + .05) >= 4.5 || (t + .05) / (high + .05) >= 4.5);
    });
    if (safe) return percent;
  }
  return 0;
}

/** Mount optional demo controls. Call the returned function on unmount. */
export function mountGlassControls(container, root = document.documentElement) {
  if (!(container instanceof Element) || !(root instanceof Element)) throw new TypeError("Expected DOM elements");
  const previous = {
    mode: root.getAttribute("data-design-glass"),
    alpha: root.style.getPropertyValue(alphaToken),
    priority: root.style.getPropertyPriority(alphaToken)
  };
  const id = "design-glass-" + ++instance;
  const panel = document.createElement("div");
  panel.className = "design-glass-settings";
  panel.innerHTML = `
    <label class="design-glass-switch">
      <input type="checkbox" role="switch" aria-describedby="${id}-note">
      <span class="design-glass-track" aria-hidden="true"></span><span>Эффект стекла</span>
    </label>
    <div class="design-glass-range">
      <span><label for="${id}">Прозрачность стекла</label> <output aria-hidden="true"></output></span>
      <input id="${id}" type="range" min="0" max="40" step="1" aria-describedby="${id}-note">
    </div>
    <small id="${id}-note" role="status"></small>`;
  container.append(panel);
  const toggle = panel.querySelector('[type="checkbox"]');
  const range = panel.querySelector('[type="range"]');
  const output = panel.querySelector("output");
  const note = panel.querySelector("small");
  const preference = matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more), (forced-colors: active)");
  const supported = CSS.supports("background", "color-mix(in srgb, white, transparent)") &&
    (CSS.supports("backdrop-filter", "blur(1px)") || CSS.supports("-webkit-backdrop-filter", "blur(1px)"));
  const initial = Number(getComputedStyle(root).getPropertyValue(alphaToken).trim() || ".88");
  let enabled = previous.mode === "on";
  let requested = Math.max(0, Math.min(40, Math.round((1 - (Number.isFinite(initial) ? initial : .88)) * 100)));

  function update(event) {
    if (event?.target === toggle) enabled = toggle.checked;
    if (event?.target === range) requested = range.valueAsNumber;
    let limit = transparencyLimit(root);
    let reason = "";
    if (preference.matches) reason = "Системные настройки требуют непрозрачный фон.";
    else if (!supported) reason = "Браузер не поддерживает эффект стекла.";
    else if (root.dataset.designGlassContrast === "opaque") reason = "В проекте выбран непрозрачный фон.";
    else if (limit === null) reason = "Для проверки контраста нужны цвета в формате #RRGGBB.";
    else if (!limit) reason = "Для читаемости текста требуется непрозрачный фон.";
    if (reason) limit = 0;
    else if (limit < 40) reason = `Для читаемости текста прозрачность ограничена до ${limit}%.`;
    if (note.textContent !== reason) note.textContent = reason;

    toggle.disabled = limit === 0;
    toggle.checked = enabled && !toggle.disabled;
    range.disabled = !toggle.checked;
    range.max = String(limit);
    range.value = String(Math.min(requested, limit));
    output.value = range.value + "%";
    range.setAttribute("aria-valuetext", output.value);
    const alpha = String((100 - range.valueAsNumber) / 100);
    if (root.style.getPropertyValue(alphaToken) !== alpha) root.style.setProperty(alphaToken, alpha);
    root.setAttribute("data-design-glass", toggle.checked ? "on" : "off");
  }
  const observer = new MutationObserver(update);
  toggle.addEventListener("change", update);
  range.addEventListener("input", update);
  preference.addEventListener("change", update);
  update();
  observer.observe(root, { attributeFilter: ["data-design-theme", "data-design-style", "data-design-glass-contrast", "class", "style"] });
  return () => {
    observer.disconnect();
    preference.removeEventListener("change", update);
    toggle.removeEventListener("change", update);
    range.removeEventListener("input", update);
    panel.remove();
    if (previous.mode === null) root.removeAttribute("data-design-glass"); else root.setAttribute("data-design-glass", previous.mode);
    if (previous.alpha) root.style.setProperty(alphaToken, previous.alpha, previous.priority);
    else root.style.removeProperty(alphaToken);
  };
}
