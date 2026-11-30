"""Diagrama estructural fiel a metadatos del LLM; nunca finge activaciones internas.

Los nodos son muestras visuales de representaciones vectoriales. Los pulsos
representan fragmentos de texto efectivamente recibidos por la API de Ollama.
"""
from __future__ import annotations
from typing import Any


def parse_model_info(payload: dict[str, Any] | None, name: str = '') -> dict[str, Any]:
    """Extrae dimensiones declaradas por /api/show, tolerando distintas arquitecturas."""
    payload = payload if isinstance(payload, dict) else {}
    info = payload.get('model_info') or {}
    if not isinstance(info, dict):
        info = {}
    arch = str(info.get('general.architecture') or '').lower()
    if not arch:
        for key in info:
            if key.endswith('.block_count'):
                arch = key.removesuffix('.block_count')
                break

    def read_num(*suffixes: str) -> int | None:
        candidates = []
        if arch:
            candidates.extend(f'{arch}.{suffix}' for suffix in suffixes)
        for suffix in suffixes:
            candidates.extend(k for k in info if k.endswith('.' + suffix))
        for key in dict.fromkeys(candidates):
            val = info.get(key)
            if isinstance(val, int) and not isinstance(val, bool) and val > 0:
                return val
        return None

    details = payload.get('details') if isinstance(payload.get('details'),dict) else {}
    return {
        'model': name,
        'architecture': arch or None,
        'layers': read_num('block_count'),
        'embedding': read_num('embedding_length'),
        'heads': read_num('attention.head_count'),
        'context': read_num('context_length'),
        'family': details.get('family'),
    }


def layout_notes(info: dict) -> str:
    parts=[]
    if info.get('model'):
        parts.append(str(info['model']))
    for key,label in [('layers','bloques'),('embedding','dim. vectorial'),('heads','cabezas de atención')]:
        if info.get(key) is not None:
            parts.append(f"{info[key]} {label}")
    return ' · '.join(parts) or 'Arquitectura sin metadatos disponibles'


def neural_dot(info: dict | None, stream_chunks: int = 0, role: str = 'Principal') -> str:
    """Dibuja nodos REPRESENTATIVOS, no todas las neuronas reales.

    El color cambia con fragmentos recibidos; la variable stream_chunks no es
    una medición de pesos, gradientes, atención, activaciones ni voltaje.
    """
    info=info or {}
    columns=[
        ('Entrada\\ntokens', 5, '#C6D7E7'),
        ('Embedding\\nvector', 6, '#B9D3F3'),
        ('Atención\\ncabezas', 6, '#BCEBD9'),
        ('MLP\\nneuronas', 7, '#E4C9F3'),
        ('Salida\\nlogits', 5, '#F3D9B7'),
    ]
    # Una sola unidad por columna es una muestra visual de un tensor enorme.
    # El color activo ilustra el avance de salida observada, no actividad interna.
    active = (stream_chunks // 4) % len(columns) if stream_chunks > 0 else -1
    out=[
        'digraph Neural {', 'graph [rankdir=LR, bgcolor="transparent", pad=".18", nodesep=".12", ranksep=".55", splines=line];',
        'node [shape=circle, label="", fixedsize=true, width=.20, height=.20, penwidth=1.0, color="#516B86"];',
        'edge [arrowsize=.34, color="#8698AB77", penwidth=.8];'
    ]
    for c,(title,nn,color) in enumerate(columns):
        highlight = '#F5A623' if c==active else color
        out.append(f'subgraph cluster_{c} {{')
        out.append('color="transparent"; style="rounded";')
        out.append(f'label="{title}"; labelloc=b; fontname="Arial"; fontsize=10; fontcolor="#678398";')
        out.append('{ rank=same; ')
        for n in range(nn):
            fill = highlight if c==active and n%2==stream_chunks%2 else color
            out.append(f'layer{c}_{n} [fillcolor="{fill}",style=filled];')
        out.append('}')
        for n in range(nn-1):
            out.append(f'layer{c}_{n} -> layer{c}_{n+1} [style=invis];')
        out.append('}')
    for c in range(len(columns)-1):
        left=columns[c][1]
        right=columns[c+1][1]
        for n in range(left):
            # Sparse connections for visibility (not literal actual transformer edges).
            for destination in {n%right, (n+2)%right}:
                out.append(f'layer{c}_{n} -> layer{c+1}_{destination};')
    detail=f"{info['layers']} bloques Transformer" if info.get('layers') else 'bloques Transformer (cantidad no disponible)'
    out.append(f'labelloc=t; label="MODELO: {role.upper()} | {detail} | {stream_chunks} fragmentos de salida observados";')
    out.append('fontname="Arial"; fontsize=12; fontcolor="#63839E";')
    out.append('}')
    return '\n'.join(out)


def stream_stage(chunks: int, chars: int) -> str:
    """Estado directamente medido de la emisión de texto por API."""
    if chunks <= 0:
        return 'Esperando respuesta del modelo'
    return f'{chunks} fragmentos recibidos · {chars} caracteres observados'
