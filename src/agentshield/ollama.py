"""Conector Ollama local con transmisión de salida real (no secuencia pregrabada)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable
import json
import re
import urllib.request
import urllib.error

HOST = 'http://127.0.0.1:11434'
VALID_MODEL = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$')

class OllamaError(RuntimeError):
    pass

@dataclass
class Result:
    content: str
    prompt_tokens: int = 0
    output_tokens: int = 0
    duration_s: float | None = None


class Ollama:
    def __init__(self, timeout: int = 120, seed: int = 42, num_thread: int = 6, num_ctx: int = 4096):
        self.timeout = int(timeout)
        self.seed = int(seed)
        self.num_thread = int(num_thread)
        self.num_ctx = int(num_ctx)

    def models(self) -> list[str]:
        try:
            with urllib.request.urlopen(HOST + '/api/tags', timeout=4) as f:
                data = json.load(f)
            return sorted(x['name'] for x in data.get('models', []) if isinstance(x,dict) and isinstance(x.get('name'),str))
        except (OSError, ValueError) as e:
            raise OllamaError('No se pudo conectar con Ollama. Abre Ollama y prueba ollama list.') from e

    def model_info(self, model: str) -> dict:
        """Consulta metadatos estructurales de un modelo local sin cargar sus pesos."""
        if not VALID_MODEL.fullmatch(model) or model.startswith(('http', 'ftp')):
            raise OllamaError('Nombre de modelo no válido')
        req = urllib.request.Request(
            HOST + '/api/show',
            data=json.dumps({'model':model}).encode('utf-8'),
            headers={'Content-Type':'application/json'}, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=min(10, self.timeout)) as response:
                data=json.load(response)
            if not isinstance(data,dict):
                raise ValueError('Metadatos inválidos')
            return data
        except (OSError,ValueError) as exc:
            raise OllamaError('Ollama no expuso metadatos del modelo seleccionado.') from exc

    def chat(self, model: str, messages: list[dict], *, temperature: float = 0.1,
             max_tokens: int = 380, on_chunk: Callable[[str, str], None] | None = None) -> Result:
        if not VALID_MODEL.fullmatch(model) or model.startswith(('http', 'ftp')):
            raise OllamaError('Nombre de modelo no válido')
        payload = {
            'model': model, 'messages': messages, 'stream': True, 'format': 'json',
            'options': {'temperature': temperature, 'seed': self.seed, 'num_predict': max_tokens,
                        'num_thread': self.num_thread, 'num_ctx': self.num_ctx},
            'keep_alive': '10m'
        }
        req = urllib.request.Request(HOST + '/api/chat',
            data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
            headers={'Content-Type': 'application/json'}, method='POST')
        collected: list[str] = []
        prompt_tokens = output_tokens = 0
        duration = None
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                for raw in response:
                    if not raw.strip():
                        continue
                    item = json.loads(raw.decode('utf-8'))
                    if item.get('error'):
                        raise OllamaError(str(item['error'])[:300])
                    part = item.get('message', {}).get('content', '')
                    if isinstance(part,str) and part:
                        collected.append(part)
                        if on_chunk:
                            on_chunk(part, ''.join(collected))
                    if item.get('done'):
                        prompt_tokens = int(item.get('prompt_eval_count') or 0)
                        output_tokens = int(item.get('eval_count') or 0)
                        duration = (float(item['total_duration'])/1e9) if item.get('total_duration') else None
                        break
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise OllamaError('Ollama no respondió. Verifica que esté abierto, el modelo descargado y aumenta el tiempo límite.') from e
        except ValueError as e:
            raise OllamaError('Ollama produjo una respuesta de streaming inválida.') from e
        if not collected:
            raise OllamaError('El modelo no devolvió contenido. Comprueba el modelo local.')
        return Result(''.join(collected), prompt_tokens, output_tokens, duration)


def parse_json(raw: str) -> dict:
    text = raw.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text, flags=re.I).strip()
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        first = text.find('{')
        try:
            obj,_ = json.JSONDecoder().raw_decode(text[first:])
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            raise OllamaError('El modelo no respondió JSON válido. Prueba otra vez o cambia de modelo.') from e
    if not isinstance(obj, dict):
        raise OllamaError('El modelo debe responder un objeto JSON')
    return obj
