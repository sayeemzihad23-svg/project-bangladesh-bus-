import "./style.css";
import "./v4/v4.css";
import { Simulation } from "./v4/Simulation";

try {
  const game = new Simulation();
  game.start();
} catch (error) {
  console.error("Project Shapla V4 initialization failed:", error);
  const screen = document.createElement("section");
  screen.style.cssText = [
    "position:fixed",
    "inset:0",
    "z-index:100",
    "display:grid",
    "place-items:center",
    "padding:25px",
    "text-align:center",
    "background:#081a20",
    "color:#f5f3e9",
    "font-family:sans-serif",
  ].join(";");
  const description = error instanceof Error ? error.message : String(error);
  screen.textContent = "Project Shapla V4 could not start. Please check WebGL 2 support. " + description;
  document.body.appendChild(screen);
}
