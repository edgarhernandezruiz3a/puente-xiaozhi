#!/usr/bin/env python3
# puente.py — Cola de órdenes XiaoZhi Bridge, lista para Render Free
# Solo usa la biblioteca estándar de Python, no hay que instalar nada.
# En Render: New > Web Service > sube este archivo, Start Command: python puente.py
# Variables de entorno en Render: PUENTE_TOKEN = tu clave secreta (inventala tú)
# Render pone el puerto en la variable PORT, este archivo ya lo usa.
#
# Endpoints:
#   GET  /salud                        -> {"ok": true}
#   GET  /ordenes?token=TU_TOKEN      -> una orden o {"accion": "nada"}
#   POST /ordenes  {"token": "...", "accion": "...", "valor": "..."}
#
# Acciones válidas (v1):
#   spotify_buscar, youtube_buscar, abrir_tiktok, abrir_instagram,
#   subir_volumen, bajar_volumen, tomar_foto, grabar_video,
#   encontrar_telefono, abrir_calculadora, abrir_maps_casa, poner_alarma,
#   pausa_reproducir, siguiente_cancion, cancion_anterior, abrir_maps, buscar_google

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = int(os.environ.get("PORT", os.environ.get("ORDENES_PORT", "8004")))
TOKEN = os.environ.get("PUENTE_TOKEN", "")
ARCHIVO = os.environ.get("ORDENES_FILE", "data/ordenes.json")
ACCIONES_VALIDAS = {
    "spotify_buscar",
    "youtube_buscar",
    "abrir_tiktok",
    "abrir_instagram",
    "subir_volumen",
    "bajar_volumen",
    "tomar_foto",
    "grabar_video",
    "encontrar_telefono",
    "abrir_calculadora",
    "abrir_maps_casa",
    "poner_alarma",
    "pausa_reproducir",
    "siguiente_cancion",
    "cancion_anterior",
    "abrir_maps",
    "buscar_google",
}


def _cargar():
    try:
        with open(ARCHIVO, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _guardar(ordenes):
    os.makedirs(os.path.dirname(ARCHIVO) or ".", exist_ok=True)
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(ordenes, f, ensure_ascii=False, indent=2)


class Manejador(BaseHTTPRequestHandler):
    def _responder(self, codigo, objeto):
        cuerpo = json.dumps(objeto, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _token_ok(self, token):
        if not TOKEN or TOKEN == "TU_TOKEN_PUENTE":
            return False
        return token == TOKEN

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/salud":
            self._responder(200, {"ok": True})
            return
        if url.path != "/ordenes":
            self._responder(404, {"ok": False, "error": "ruta no encontrada"})
            return
        token = parse_qs(url.query).get("token", [""])[0]
        if not self._token_ok(token):
            self._responder(401, {"ok": False, "error": "token incorrecto"})
            return
        ordenes = _cargar()
        if not ordenes:
            self._responder(200, {"accion": "nada"})
            return
        orden = ordenes.pop(0)
        _guardar(ordenes)
        self._responder(200, orden)

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/ordenes":
            self._responder(404, {"ok": False, "error": "ruta no encontrada"})
            return
        try:
            largo = int(self.headers.get("Content-Length", 0))
            datos = json.loads(self.rfile.read(largo).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._responder(400, {"ok": False, "error": "JSON inválido"})
            return
        if not self._token_ok(datos.get("token", "")):
            self._responder(401, {"ok": False, "error": "token incorrecto"})
            return
        accion = datos.get("accion", "")
        if accion not in ACCIONES_VALIDAS:
            self._responder(400, {"ok": False, "error": "acción no válida"})
            return
        ordenes = _cargar()
        ordenes.append({"accion": accion, "valor": datos.get("valor", "")})
        _guardar(ordenes)
        self._responder(200, {"ok": True})

    def log_message(self, formato, *args):
        pass


if __name__ == "__main__":
    servidor = ThreadingHTTPServer(("0.0.0.0", PORT), Manejador)
    print(f"Puente XiaoZhi Bridge en puerto {PORT}", flush=True)
    servidor.serve_forever()
