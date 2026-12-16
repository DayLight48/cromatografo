const announcer = document.getElementById("announcer");

function flash(button, text) {
  const label = button.querySelector(".copy-label");
  label.dataset.original ??= label.textContent;
  label.textContent = text;
  button.classList.add("is-copied");
  clearTimeout(button.flashTimer);
  button.flashTimer = setTimeout(() => {
    label.textContent = label.dataset.original;
    button.classList.remove("is-copied");
  }, 1600);
}

async function copy(button, text, announcement) {
  try {
    await navigator.clipboard.writeText(text);
    flash(button, "Copiado");
    announcer.textContent = announcement;
  } catch {
    flash(button, "No se pudo copiar");
  }
}

const readings = [...document.querySelectorAll(".reading")];

for (const button of readings) {
  button.addEventListener("click", () =>
    copy(button, button.dataset.hex, `${button.dataset.hex} copiado`),
  );
}

document.querySelector(".copy-all")?.addEventListener("click", (event) => {
  const lines = readings.map((b, i) => `  --color-${i + 1}: ${b.dataset.hex};`);
  copy(event.currentTarget, `:root {\n${lines.join("\n")}\n}`, "Paleta copiada como variables CSS");
});

// Formulario: nombre y vista previa del archivo elegido, arrastrar y estado de envío.
const form = document.querySelector(".instrument");
const input = document.getElementById("image");
const chamber = document.querySelector(".chamber");
const run = form.querySelector(".run");

input.addEventListener("change", () => {
  const file = input.files[0];
  if (!file) return;
  const maxBytes = Number(input.dataset.maxBytes);
  const tooLarge = file.size > maxBytes;
  // El servidor también lo rechaza, pero así no se sube un archivo enorme para nada.
  input.setCustomValidity(
    tooLarge ? `La imagen supera el límite de ${maxBytes / 1048576} MB.` : "",
  );
  if (tooLarge) return input.reportValidity();

  chamber.querySelector(".chamber-name").textContent = file.name;
  let preview = chamber.querySelector(".preview");
  if (!preview) {
    preview = document.createElement("img");
    preview.className = "preview";
    preview.alt = "Vista previa de la imagen elegida";
    preview.onerror = () => preview.remove(); // el navegador no sabe mostrarlo: sin icono roto
    chamber.prepend(preview);
  }
  URL.revokeObjectURL(preview.dataset.url);
  preview.src = preview.dataset.url = URL.createObjectURL(file);
});

for (const type of ["dragenter", "dragover"]) {
  input.addEventListener(type, () => chamber.classList.add("is-dragging"));
}
for (const type of ["dragleave", "drop"]) {
  input.addEventListener(type, () => chamber.classList.remove("is-dragging"));
}

form.addEventListener("submit", () => {
  run.disabled = true;
  run.textContent = "Analizando…";
});

// Al volver con el botón Atrás el navegador restaura la página tal cual: reactivar el botón.
window.addEventListener("pageshow", () => {
  run.disabled = false;
  run.textContent = "Analizar imagen";
});
