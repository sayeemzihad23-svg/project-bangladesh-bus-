import "./style.css";
import { Game } from "./core/Game";

try {
  const game = new Game();
  game.start();
} catch (error) {
  console.error("Game initialization failed:", error);
  const message = document.createElement("div");
  message.style.cssText = [
    "position:fixed", "inset:0", "z-index:100", "display:grid",
    "place-items:center", "padding:30px", "background:#081a20",
    "color:#f5f3e9", "text-align:center"
  ].join(";");
  message.textContent = "Unable to start the 3D engine. Use an updated browser with WebGL 2 enabled.";
  document.body.appendChild(message);
}
