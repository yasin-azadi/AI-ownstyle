/* OWNSTYLE frontend: plain JavaScript, no framework.
   All model-generated text is inserted with textContent, never innerHTML. */
(() => {
  "use strict";

  const form = document.getElementById("profile-form");
  const submitBtn = document.getElementById("submit-btn");
  const errorBox = document.getElementById("form-error");
  const emptyState = document.getElementById("empty-state");
  const loading = document.getElementById("loading");
  const output = document.getElementById("output");

  // Must match the defaults in app/Schema/profile.py.
  const DEFAULTS = { style_preference: "any", budget: "medium" };

  const prettify = (value) => {
    const text = value.replace(/_/g, " ");
    return text.charAt(0).toUpperCase() + text.slice(1);
  };

  /* Small DOM helper: el("div", {class: "x"}, "text" | Node ...) */
  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (value !== null && value !== undefined) node.setAttribute(key, value);
    }
    for (const child of children) {
      if (child === null || child === undefined) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  /* ---------- dropdown options come from the backend ---------- */
  async function loadOptions() {
    try {
      const response = await fetch("/api/options");
      if (!response.ok) throw new Error("options request failed");
      const options = await response.json();

      form.querySelectorAll("select[data-options]").forEach((select) => {
        const values = options[select.dataset.options] || [];
        if (select.hasAttribute("data-optional")) {
          select.append(new Option("Not specified", ""));
        } else if (select.required) {
          // Force an explicit choice instead of silently using the first value.
          select.append(new Option("Choose...", ""));
        }
        values.forEach((value) => select.append(new Option(prettify(value), value)));
        if (DEFAULTS[select.name]) select.value = DEFAULTS[select.name];
      });
    } catch (err) {
      showError("Could not load the form options. Check that the server is running and reload the page.");
      submitBtn.disabled = true;
    }
  }

  /* ---------- form -> JSON ---------- */
  function readProfile() {
    const data = new FormData(form);
    const text = (name) => String(data.get(name) ?? "").trim();
    const number = (name) => (text(name) === "" ? null : Number(text(name)));

    const profile = {
      age: number("age"),
      gender: text("gender"),
      height_cm: number("height_cm"),
      weight_kg: number("weight_kg"),
      body_type: text("body_type") || null,
      skin_undertone: text("skin_undertone") || null,
      occasion: text("occasion"),
      season: text("season"),
      style_preference: text("style_preference"),
      budget: text("budget"),
      favorite_colors: text("favorite_colors")
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean),
      notes: text("notes") || null,
    };

    // Drop empty optional fields so the backend applies its own defaults.
    Object.keys(profile).forEach((key) => {
      if (profile[key] === null) delete profile[key];
    });
    return profile;
  }

  /* ---------- errors ---------- */
  function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
  }
  function clearError() {
    errorBox.hidden = true;
    errorBox.textContent = "";
    form.querySelectorAll("[aria-invalid]").forEach((n) => n.removeAttribute("aria-invalid"));
  }

  /* FastAPI returns {"detail": "text"} or {"detail": [{loc, msg}, ...]} for validation errors. */
  function describeError(status, body) {
    if (status === 422 && Array.isArray(body?.detail)) {
      return body.detail
        .map((item) => {
          const field = item.loc?.[item.loc.length - 1];
          if (field) {
            const input = form.elements[field];
            if (input && "setAttribute" in input) input.setAttribute("aria-invalid", "true");
          }
          return `${prettify(String(field ?? "input"))}: ${item.msg}`;
        })
        .join(" ");
    }
    if (typeof body?.detail === "string") return body.detail;
    return `Something went wrong (HTTP ${status}). Please try again.`;
  }

  /* ---------- rendering ---------- */
  function renderOutfit(outfit) {
    const pieces = el("dl", { class: "pieces" });
    const addPiece = (label, value) => {
      if (!value) return;
      pieces.append(el("dt", {}, label), el("dd", {}, value));
    };
    addPiece("Top", outfit.top);
    addPiece("Bottom", outfit.bottom);
    addPiece("Outerwear", outfit.outerwear);
    addPiece("Footwear", outfit.footwear);
    if (outfit.accessories?.length) addPiece("Accessories", outfit.accessories.join(", "));

    const card = el("article", { class: "tag" }, el("h4", {}, outfit.title), pieces);

    if (outfit.colors?.length) {
      const swatches = el("ul", { class: "swatches", "aria-label": "Colors" });
      outfit.colors.forEach((color) => swatches.append(el("li", {}, color)));
      card.append(swatches);
    }
    card.append(el("p", { class: "why" }, outfit.why_it_works));
    return card;
  }

  function renderResult(result) {
    const { recommendation: rec } = result;
    output.replaceChildren();

    output.append(el("div", { class: "summary" }, el("h3", {}, rec.style_name), el("p", {}, rec.summary)));

    const outfits = el("div", { class: "outfits" });
    rec.outfits.forEach((outfit) => outfits.append(renderOutfit(outfit)));
    output.append(outfits);

    if (rec.tips?.length) {
      const list = el("ul");
      rec.tips.forEach((tip) => list.append(el("li", {}, tip)));
      output.append(el("div", { class: "tips" }, el("h3", {}, "Styling tips"), list));
    }

    output.append(el("p", { class: "meta" }, `Recommendation #${result.id} · generated by the "${result.provider}" engine`));
  }

  function setState(state) {
    emptyState.hidden = state !== "empty";
    loading.hidden = state !== "loading";
    output.hidden = state !== "result";
  }

  /* ---------- submit ---------- */
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError();

    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    submitBtn.disabled = true;
    setState("loading");

    try {
      const response = await fetch("/api/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(readProfile()),
      });
      const body = await response.json().catch(() => null);

      if (!response.ok) {
        showError(describeError(response.status, body));
        setState("empty");
        return;
      }

      renderResult(body);
      setState("result");
      output.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      showError("Could not reach the server. Check your connection and try again.");
      setState("empty");
    } finally {
      submitBtn.disabled = false;
    }
  });

  loadOptions();
})();
