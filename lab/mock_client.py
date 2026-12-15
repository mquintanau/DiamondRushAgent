"""Cliente simulado con la misma forma que `anthropic.Anthropic()` (solo lo que usa
lab/llm_agent.py). Permite probar el bucle agentico sin API key (--dry-run).

Politica simulada:
  * planificador: elige la submeta factible de menor costo (equivale a 'mas
    cercana primero' sin backtracking) y deshace si recibe una advertencia.
  * directo: mueve al azar.
"""
from __future__ import annotations

import random
import re
from types import SimpleNamespace


class _Messages:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.n = 0

    def create(self, **kw):
        self.n += 1
        last = kw["messages"][-1]["content"]
        text = last if isinstance(last, str) else "\n".join(
            c["content"] for c in last if isinstance(c, dict) and c.get("type") == "tool_result")
        tool_names = {t["name"] for t in kw["tools"]}
        if "ejecutar_submeta" in tool_names:
            if "ADVERTENCIA" in text:
                block = self._tool("deshacer", {"razon": "estado sin solucion"})
            else:
                opts = [(int(c), int(i)) for i, c in re.findall(r"^\s+(\d+)\..*-> (\d+) movimientos", text, re.M)]
                if not opts:
                    block = self._tool("deshacer", {"razon": "sin opciones"})
                    return SimpleNamespace(content=[block], stop_reason="tool_use", usage=self._usage())
                cost, i = min(opts)
                block = self._tool("ejecutar_submeta", {"id": i, "razon": f"la mas barata ({cost})"})
        else:
            seq = "".join(self.rng.choice("UDLR") for _ in range(8))
            block = self._tool("mover", {"secuencia": seq})
        return SimpleNamespace(content=[block], stop_reason="tool_use", usage=self._usage())

    def _tool(self, name, args):
        return SimpleNamespace(type="tool_use", id=f"toolu_mock_{self.n}", name=name, input=args)

    def _end(self):
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="No se que hacer.")],
                               stop_reason="end_turn", usage=self._usage())

    @staticmethod
    def _usage():
        return SimpleNamespace(input_tokens=0, output_tokens=0, cache_read_input_tokens=0,
                               cache_creation_input_tokens=0)


class MockAnthropic:
    def __init__(self, seed: int = 0):
        self.beta = SimpleNamespace(messages=_Messages(seed))
