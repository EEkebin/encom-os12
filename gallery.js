const image = document.querySelector("#screen");
const captureLinks = document.querySelectorAll("[data-mode]");
const fullImage = document.querySelector("#full-image");
const expand = document.querySelector("#expand");
const caption = document.querySelector("#caption");
const screens = {
  shell: ["Shell view", "ENCOM running on Debian with a shell, system data and an on-screen keyboard."],
  files: ["File index", "The file index displays the ENCOM project directory alongside the running shell."]
};

for (const link of captureLinks) {
  link.addEventListener("click", (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const [label, description] = screens[link.dataset.mode];
    image.src = link.href;
    image.alt = description;
    fullImage.href = expand.href = link.href;
    fullImage.setAttribute("aria-label", "Open the full-size " + label.toLowerCase() + " screenshot");
    caption.lastChild.textContent = " " + label;
    for (const item of captureLinks) item.removeAttribute("aria-current");
    link.setAttribute("aria-current", "true");
  });
}
