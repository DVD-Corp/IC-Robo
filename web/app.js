/*
 * Versão web do simulador IC-Robo.
 *
 * Este arquivo cuida SÓ da apresentação: botões, desenho no <canvas> e
 * painel de cálculos. Toda a lógica (planejador, CNAPs, ciclos, mensagens)
 * roda em Python, no navegador, via Pyodide, usando o MESMO código da versão
 * desktop (src/ic_robo/). A conversa com o Python passa por web/ponte.py.
 *
 * Fluxo:
 *   1. carregarPython(): baixa o Pyodide e grava os arquivos .py listados em
 *      py/manifest.json no sistema de arquivos virtual do navegador;
 *   2. cada botão chama uma função da ponte -> recebe um JSON -> aplicar().
 */

"use strict";

const ATRASO_MS = 150;            // mesmo tempo entre passos da versão desktop
const MAX_TRECHOS_REGISTRO = 8000; // limita o painel para não ficar lento
const TRECHOS_DESCARTADOS = 2000;

const CORES = {
  grade: "#e3e6eb",
  robo: "#a21caf",
  rastro: "#d9a8e6",
  obstaculo: "#e11d48",
  livre: "#16a34a",
  bloqueada: "#b91c1c",
};

const $ = (id) => document.getElementById(id);

let ponte = null;       // módulo Python "ponte"
let estado = null;      // último estado recebido do Python
let agendado = null;    // id do setTimeout do próximo passo
let geometria = { ox: 0, oy: 0, cs: 1 }; // centro e tamanho da célula (px)

// --------------------------------------------------------------- Python

async function carregarPython() {
  const pyodide = await loadPyodide();
  $("texto-carregando").textContent = "Carregando o simulador…";

  const arquivos = await (await fetch("py/manifest.json")).json();
  await Promise.all(arquivos.map(async (caminho) => {
    const resposta = await fetch(`py/${caminho}`);
    if (!resposta.ok) throw new Error(`Não foi possível baixar ${caminho}`);
    const pasta = caminho.split("/").slice(0, -1).join("/");
    if (pasta) pyodide.FS.mkdirTree(pasta);
    pyodide.FS.writeFile(caminho, await resposta.text());
  }));

  ponte = pyodide.pyimport("ponte");
}

/** Chama uma função de web/ponte.py e devolve a resposta já convertida. */
function chamar(funcao, ...args) {
  return JSON.parse(ponte[funcao](...args.map(String)));
}

// -------------------------------------------------------------- exibição

/** Mostra uma resposta da ponte (equivale a InterfaceRobo._aplicar). */
function aplicar(resposta) {
  estado = resposta.estado;
  if (resposta.aviso) {
    alert(`${resposta.aviso.titulo}\n\n${resposta.aviso.mensagem}`);
  }
  if (resposta.limpar_registro) $("registro").replaceChildren();
  escreverRegistro(resposta.linhas || []);
  $("rotulo-origem").value = estado.rotulo_origem;
  $("rotulo-destino").value = estado.rotulo_destino;
  desenhar();
  if (resposta.status != null) $("status").textContent = resposta.status;

  agendado = resposta.continuar ? setTimeout(passo, ATRASO_MS) : null;
  return resposta;
}

function escreverRegistro(linhas) {
  if (!linhas.length) return;
  const registro = $("registro");
  const fragmento = document.createDocumentFragment();
  for (const [texto, etiqueta] of linhas) {
    const trecho = document.createElement("span");
    if (etiqueta) trecho.className = etiqueta;
    trecho.textContent = texto;
    fragmento.appendChild(trecho);
  }
  registro.appendChild(fragmento);
  if (registro.childElementCount > MAX_TRECHOS_REGISTRO) {
    for (let i = 0; i < TRECHOS_DESCARTADOS; i++) registro.firstChild.remove();
  }
  registro.scrollTop = registro.scrollHeight;
}

// ---------------------------------------------------------------- canvas
// Mesma geometria de src/ic_robo/interface/plano_cartesiano.py.

function paraTela(x, y) {
  const { ox, oy, cs } = geometria;
  return [ox + x * cs, oy - y * cs];
}

function paraPlano(px, py) {
  const { ox, oy, cs } = geometria;
  return [Math.round((px - ox) / cs), Math.round((oy - py) / cs)];
}

function desenhar() {
  const canvas = $("plano");
  const escala = window.devicePixelRatio || 1;
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  if (!estado || w < 20 || h < 20) return;

  // Ajusta a resolução interna à tela (fica nítido em telas de alta densidade).
  if (canvas.width !== Math.round(w * escala) || canvas.height !== Math.round(h * escala)) {
    canvas.width = Math.round(w * escala);
    canvas.height = Math.round(h * escala);
  }
  const c = canvas.getContext("2d");
  c.setTransform(escala, 0, 0, escala, 0, 0);
  c.clearRect(0, 0, w, h);

  const L = estado.limite;
  const cs = Math.min(w, h) / (2 * L + 1 + 4); // +4: margem para eixos
  geometria = { ox: w / 2, oy: h / 2, cs };
  const { ox, oy } = geometria;
  const obstaculos = new Set(estado.obstaculos.map(([x, y]) => `${x},${y}`));

  // Grade (bordas das células).
  const meia = (L + 0.5) * cs;
  c.strokeStyle = CORES.grade;
  c.lineWidth = 1;
  c.beginPath();
  for (let i = -L; i <= L + 1; i++) {
    const p = (i - 0.5) * cs;
    c.moveTo(ox + p, oy - meia); c.lineTo(ox + p, oy + meia);
    c.moveTo(ox - meia, oy + p); c.lineTo(ox + meia, oy + p);
  }
  c.stroke();

  // Ponto no centro de cada célula disponível.
  const r = Math.max(1.6, cs * 0.07);
  c.fillStyle = "#000";
  c.beginPath();
  for (let x = -L; x <= L; x++) {
    for (let y = -L; y <= L; y++) {
      if (obstaculos.has(`${x},${y}`)) continue;
      const [px, py] = paraTela(x, y);
      c.moveTo(px + r, py);
      c.arc(px, py, r, 0, 2 * Math.PI);
    }
  }
  c.fill();

  // Rastro: linha + pontos.
  const trilha = estado.trilha;
  if (trilha.length > 1) {
    c.strokeStyle = CORES.rastro;
    c.lineWidth = Math.max(2, cs * 0.12);
    c.lineCap = c.lineJoin = "round";
    c.beginPath();
    trilha.forEach(([x, y], i) => {
      const [px, py] = paraTela(x, y);
      i ? c.lineTo(px, py) : c.moveTo(px, py);
    });
    c.stroke();
  }
  c.fillStyle = CORES.rastro;
  for (const [x, y] of trilha) circulo(c, ...paraTela(x, y), cs * 0.17, true);

  // Obstáculos.
  const m = cs * 0.08;
  c.fillStyle = CORES.obstaculo;
  for (const [x, y] of estado.obstaculos) {
    const [px, py] = paraTela(x, y);
    c.fillRect(px - cs / 2 + m, py - cs / 2 + m, cs - 2 * m, cs - 2 * m);
  }

  // Células lidas no último passo (verde = livre, vermelho = bloqueada).
  c.lineWidth = 2;
  for (const analise of estado.analises) {
    analise.coordenadas.forEach(([x, y], i) => {
      if (Math.abs(x) > L || Math.abs(y) > L) return;
      c.strokeStyle = analise.evidencias[i] >= estado.le ? CORES.bloqueada : CORES.livre;
      circulo(c, ...paraTela(x, y), cs * 0.30, false);
    });
  }

  // Eixos X e Y.
  const ext = (L + 1.4) * cs;
  c.strokeStyle = c.fillStyle = "#000";
  c.lineWidth = 2;
  seta(c, ox - ext, oy, ox + ext, oy);
  seta(c, ox, oy + ext, ox, oy - ext);
  c.font = "bold 15px 'Segoe UI', sans-serif";
  c.textAlign = "center";
  c.textBaseline = "middle";
  c.fillText("X", ox + ext + cs * 0.6, oy);
  c.fillText("Y", ox, oy - ext - cs * 0.6);

  // Destino (contorno tracejado) e robô.
  if (estado.destino) {
    const [dx, dy] = paraTela(...estado.destino);
    c.strokeStyle = CORES.robo;
    c.setLineDash([3, 2]);
    c.strokeRect(dx - cs / 2 + m, dy - cs / 2 + m, cs - 2 * m, cs - 2 * m);
    c.setLineDash([]);
  }
  const [rx, ry] = paraTela(...estado.robo);
  const s = cs * 0.28;
  c.fillStyle = CORES.robo;
  c.fillRect(rx - s, ry - s, 2 * s, 2 * s);
}

function circulo(c, x, y, raio, preencher) {
  c.beginPath();
  c.arc(x, y, raio, 0, 2 * Math.PI);
  preencher ? c.fill() : c.stroke();
}

/** Linha com ponta de seta nas duas extremidades. */
function seta(c, x1, y1, x2, y2) {
  c.beginPath();
  c.moveTo(x1, y1);
  c.lineTo(x2, y2);
  c.stroke();
  for (const [ax, ay, bx, by] of [[x1, y1, x2, y2], [x2, y2, x1, y1]]) {
    const ang = Math.atan2(ay - by, ax - bx);
    c.beginPath();
    c.moveTo(ax, ay);
    c.lineTo(ax - 12 * Math.cos(ang - 0.35), ay - 12 * Math.sin(ang - 0.35));
    c.lineTo(ax - 12 * Math.cos(ang + 0.35), ay - 12 * Math.sin(ang + 0.35));
    c.closePath();
    c.fill();
  }
}

// ---------------------------------------------------------------- ações

function cancelarAgendado() {
  if (agendado !== null) clearTimeout(agendado);
  agendado = null;
}

function campos() {
  return ["xo", "yo", "xd", "yd"].map((id) => $(id).value.trim());
}

function executar() {
  if (estado && estado.executando) return;
  const resposta = chamar("iniciar", ...campos());
  if (resposta.continuar) {
    // Primeiro passo imediato, como na versão desktop.
    resposta.continuar = false;
    aplicar(resposta);
    passo();
  } else {
    aplicar(resposta);
  }
}

function passo() {
  agendado = null;
  aplicar(chamar("passo"));
}

function parar() {
  cancelarAgendado();
  aplicar(chamar("parar"));
}

function resetar() {
  cancelarAgendado();
  for (const id of ["xo", "yo", "xd", "yd"]) $(id).value = "";
  aplicar(chamar("resetar"));
}

function carregarExemplo() {
  const resposta = chamar("exemplo");
  if (resposta.campos) {
    ["xo", "yo", "xd", "yd"].forEach((id, i) => { $(id).value = resposta.campos[i]; });
  }
  aplicar(resposta);
}

function exportar() {
  const resposta = aplicar(chamar("exportar"));
  const blob = new Blob([resposta.arquivo], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "obstaculos.json";
  link.click();
  URL.revokeObjectURL(link.href);
}

async function importar(arquivo) {
  if (!arquivo) return;
  const texto = await arquivo.text();
  // Origem e destino digitados não podem receber obstáculo
  // (pares com campo vazio ou inválido são ignorados, como no desktop).
  const inteiro = (t) => /^[-+]?\d+$/.test(t);
  const [xo, yo, xd, yd] = campos();
  const digitadas = [[xo, yo], [xd, yd]]
    .filter(([x, y]) => inteiro(x) && inteiro(y))
    .map(([x, y]) => [Number(x), Number(y)]);
  const resposta = aplicar(chamar("importar", texto, JSON.stringify(digitadas)));
  if (!resposta.aviso) {
    const total = resposta.estado.obstaculos.length;
    alert(`Importação concluída\n\n${total} obstáculo(s) importado(s).\nA lista anterior foi substituída.`);
  }
}

function ligarEventos() {
  $("executar").onclick = executar;
  $("coordenadas").onsubmit = (e) => { e.preventDefault(); executar(); };
  $("parar").onclick = parar;
  $("resetar").onclick = resetar;
  $("adicionar").onclick = () => aplicar(chamar("adicionar", $("ox").value, $("oy").value));
  $("form-obstaculo").onsubmit = (e) => { e.preventDefault(); $("adicionar").click(); };
  $("remover").onclick = () => aplicar(chamar("remover", $("ox").value, $("oy").value));
  $("limpar").onclick = () => aplicar(chamar("limpar"));
  $("exemplo").onclick = carregarExemplo;
  $("exportar").onclick = exportar;
  $("importar").onclick = () => $("arquivo").click();
  $("arquivo").onchange = (e) => { importar(e.target.files[0]); e.target.value = ""; };

  $("plano").addEventListener("click", (e) => {
    const area = e.target.getBoundingClientRect();
    const [x, y] = paraPlano(e.clientX - area.left, e.clientY - area.top);
    aplicar(chamar("clique", x, y));
  });
  new ResizeObserver(desenhar).observe($("plano"));
}

// ----------------------------------------------------------- autoteste
// Abra a página com ?autoteste=1 para rodar o exemplo da taça sem animação
// e escrever o resultado na página (usado para verificar a publicação).

function autoteste() {
  carregarExemplo();
  let resposta = chamar("iniciar", ...campos());
  aplicar({ ...resposta, continuar: false });
  let passos = 0;
  do {
    resposta = chamar("passo");
    aplicar({ ...resposta, continuar: false });
    passos++;
  } while (resposta.continuar && passos < 100000);

  const resultado = { status: resposta.status, trilha: resposta.estado.trilha, passos };
  const saida = document.createElement("pre");
  saida.id = "resultado-autoteste";
  saida.textContent = JSON.stringify(resultado);
  document.body.appendChild(saida);
  document.title = `AUTOTESTE: ${resposta.status}`;
}

// ---------------------------------------------------------------- início

(async function iniciar() {
  try {
    await carregarPython();
  } catch (erro) {
    $("texto-carregando").textContent =
      "Não foi possível carregar o simulador. Verifique a conexão e recarregue a página.";
    document.querySelector(".girando").remove();
    console.error(erro);
    return;
  }
  ligarEventos();
  aplicar(chamar("consultar"));
  $("status").textContent = "Pronto.";
  $("carregando").classList.add("oculto");

  if (new URLSearchParams(location.search).has("autoteste")) autoteste();
})();
