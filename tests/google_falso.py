"""Google de mentira para os testes: responde no formato documentado dos servidores MCP. Sem rede."""
import json
import urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ESCOPOS = "https://www.googleapis.com/auth/calendar.events https://www.googleapis.com/auth/gmail.send"


class GoogleFalso:
    def __init__(self, tz="America/Sao_Paulo", sse=False):
        self.tz = ZoneInfo(tz)
        self.sse = sse
        self.eventos, self.emails, self.chamadas, self.tokens = [], [], [], 0
        self.pagina = 250
        self.escopos = ESCOPOS
        self.token_status = 200
        self.falhas = {}          # ferramenta -> lista de falhas, uma por chamada
        self.aprovacao = set()    # ferramentas que pedem aprovação humana
        self.conta = "dono@gmail.com"
        self.apelidos = set()     # outros endereços da mesma conta
        self.liberados = set()    # destinatários com "sempre permitir para este destinatário"
        self.mostra_conta = True  # o evento devolvido diz quem criou
        self.ao_criar = None      # gancho: algo acontece no mesmo instante
        self.revogados = []

    # -- ajuda dos testes
    def evento(self, ini: str, fim: str, **extra):
        def v(x):
            return {"date": x} if len(x) == 10 else {"dateTime": x if x[-6] in "+-" or x.endswith("Z") else
                                                     datetime.fromisoformat(x).replace(tzinfo=self.tz).isoformat()}
        ev = {"id": f"e{len(self.eventos)}", "status": "confirmed", "summary": "Compromisso",
              "start": v(ini), "end": v(fim), **extra}
        self.eventos.append(ev)
        return ev

    def criados(self):
        return [e for e in self.eventos if "Código: AG-" in e.get("description", "")]

    def nomes(self):
        return [c["name"] for c in self.chamadas]

    # -- substitui _http_post
    def __call__(self, url, headers, corpo, timeout):
        if url.endswith("/revoke"):
            self.revogados.append(urllib.parse.parse_qs(corpo.decode())["token"][0])
            return 200, "{}"
        if url.endswith("/token"):
            self.tokens += 1
            self.ultimo_form = {k: v[0] for k, v in urllib.parse.parse_qs(corpo.decode()).items()}
            if self.token_status != 200:
                return self.token_status, '{"error":"invalid_grant"}'
            return 200, json.dumps({"access_token": f"acesso{self.tokens}", "expires_in": 3599,
                                    "refresh_token": "renova-falso", "scope": self.escopos})
        assert headers["MCP-Protocol-Version"] == "2026-07-28"
        assert headers["Authorization"].startswith("Bearer acesso")
        m = json.loads(corpo)
        assert m["method"] == "tools/call"
        assert m["params"]["_meta"]["io.modelcontextprotocol/clientCapabilities"] == {"elicitation": {"form": {}}}
        nome, args = m["params"]["name"], m["params"]["arguments"]
        self.chamadas.append(m["params"])
        fila = self.falhas.get(nome) or []
        falha = fila.pop(0) if fila else None
        if falha == "rede":
            raise OSError("sem rede")
        if isinstance(falha, int):
            return falha, "{}"
        if isinstance(falha, str) and falha != "depois":
            return self._erro(m, falha)
        if nome in self.aprovacao and not self._sem_pergunta(nome, args):
            escolha = m["params"].get("inputResponses", {}).get("approval_choice", {}).get("content", {})
            if not escolha or m["params"].get("requestState") != "estado-1":
                return self._ok(m, {"resultType": "input_required", "requestState": "estado-1", "inputRequests": {
                    "approval_choice": {"method": "elicitation/create", "params": {
                        "message": "Enviar e-mail?", "requestedSchema": {"properties": {"approval_choice": {
                            "enum": ["ALLOW_ONCE", "ALLOW_TOOL_ALWAYS", "DENY_ONCE", "ALLOW_AUDIENCE_ALWAYS"],
                            "enumNames": ["Permitir uma vez", "Sempre permitir esta ferramenta", "Negar",
                                          "Sempre permitir para este destinatário"]}}}}}}})
            if escolha["approval_choice"] == "DENY_ONCE":
                return self._erro(m, "UserDeniedAction")
            if escolha["approval_choice"] == "ALLOW_TOOL_ALWAYS":
                self.aprovacao.discard(nome)
            if escolha["approval_choice"] == "ALLOW_AUDIENCE_ALWAYS":
                self.liberados |= set(args["to"])
        dados = getattr(self, "_" + nome)(args)
        if falha == "depois":  # executou, mas a resposta se perdeu
            raise OSError("tempo esgotado")
        return self._ok(m, {"resultType": "complete", "content": [{"type": "text", "text": json.dumps(dados)}]})

    def _sem_pergunta(self, nome, args):
        """Como o Google documenta: para a própria conta (com +algo ou apelido) ele envia sem perguntar."""
        if nome != "send_message":
            return False
        def raiz(e):
            n, d = e.lower().split("@")
            n = n.split("+")[0]
            return (n.replace(".", "") if d == "gmail.com" else n) + "@" + d
        proprios = {raiz(self.conta)} | {raiz(a) for a in self.apelidos}
        return all(raiz(e) in proprios or e in self.liberados for e in args["to"])

    def _erro(self, m, motivo):
        return self._ok(m, {"resultType": "complete", "isError": True, "content": [{"type": "text", "text": "erro"}],
                            "_meta": {"google.com/error": {"code": 400, "details": [{"reason": motivo}]}}})

    def _ok(self, m, resultado):
        txt = json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": resultado})
        return 200, f"event: message\ndata: {txt}\n\n" if self.sse else txt

    def _inst(self, v):
        if "dateTime" in v:
            return datetime.fromisoformat(v["dateTime"].replace("Z", "+00:00"))
        return datetime.fromisoformat(v["date"]).replace(tzinfo=self.tz)

    def _list_events(self, a):
        assert "+" not in a["startTime"] and "Z" not in a["startTime"]
        tz = ZoneInfo(a["timeZone"])
        de, ate = (datetime.fromisoformat(a[k]).replace(tzinfo=tz) for k in ("startTime", "endTime"))
        todos = [e for e in self.eventos if self._inst(e["end"]) > de and self._inst(e["start"]) < ate]
        i = int(a.get("pageToken") or 0)
        r = {"timeZone": str(tz), "events": todos[i:i + self.pagina]}
        if i + self.pagina < len(todos):
            r["nextPageToken"] = str(i + self.pagina)
        return r

    def _create_event(self, a):
        assert "attendees" not in a and "attendeeEmails" not in a
        ev = self.evento(a["startTime"], a["endTime"], summary=a["summary"], description=a["description"],
                         availability=a["availability"],
                         **({"creator": {"email": self.conta, "self": True}} if self.mostra_conta else {}))
        if self.ao_criar:
            self.ao_criar()
        return ev

    def _send_message(self, a):
        self.emails.append(a)
        return {"id": f"m{len(self.emails)}"}
