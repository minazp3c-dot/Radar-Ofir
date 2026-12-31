"""Busca diária do Radar OFIR no PNCP. Usa só a biblioteca padrão do Python."""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

API = "https://pncp.gov.br/api/search/"
SITE = "https://pncp.gov.br/app/editais/"
BRT = timezone(timedelta(hours=-3))
BUSCAS = ["credenciamento artistas shows musicais", "apresentação artística show musical",
          "contratação bandas DJs", "hip hop", "festival de música", "grupos musicais eventos culturais"]
PAGINAS, TAMANHO, SUMIU_DIAS = 3, 50, 7

SERVE = re.compile(r"\b(shows? (music|artist|de|para|em)|apresentac\w+ (music|artist)|artistas?|bandas? (music|e|de|,)|bandas,|grupos? music|djs?|hip ?hop|rap|trap|discotecagem|festival de musica)")
NAO = re.compile(r"instrumentos? music|banda larga|pirotecn|fogos de artificio|artes? marcia|material (didatico|escolar)|uniforme")
REGIONAL = re.compile(r"(artist|banda|grupo|music|talento|reconhecimento)[^.;]{0,60}\b(loca(l|is)|regiona(l|is))\b")


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)).replace("-", " ").lower()).strip()


def titulo(desc):
    s = re.sub(r"^\s*(\[[^\]]*\]\s*-?\s*)+", "", desc or "").strip()
    if sum(c.isupper() for c in s) > sum(c.islower() for c in s):
        s = s.lower()
    s = s[:1].upper() + s[1:]
    return s if len(s) <= 170 else s[:170].rsplit(" ", 1)[0] + "..."


def converter(x):
    """Resultado do PNCP -> item do radar, ou None se não serve."""
    m = re.fullmatch(r"/compras/(\d{14})/(\d{4})/(\d+)", x.get("item_url") or "")
    prazo = (x.get("data_fim_vigencia") or "")[:16]
    if not m or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", prazo):
        return None
    if x.get("cancelado") or not (x.get("situacao_nome") or "").startswith("Divulgada"):
        return None
    d = norm(x.get("description"))
    if not SERVE.search(d) or NAO.search(d):
        return None
    cidade = x.get("municipio_nome") or ""
    if "credenciamento" in norm(x.get("modalidade_licitacao_nome")):
        so_da_cidade = re.search(r"artist(?:(?!event|festiv)[^.;]){0,60}\bde " + re.escape(norm(cidade)) + r"\b", d)
        t = "r" if REGIONAL.search(d) or (cidade and so_da_cidade) else "d"
        w = ("O resumo fala em artistas locais ou regionais. Pergunte se aceitam gente de fora."
             if t == "r" else "O resumo não limita a artistas da região. Confirme no edital.")
        if re.search(r"pessoas? juridicas?", d) and "fisica" not in d:
            w += " Parece aceitar só quem tem CNPJ."
    else:
        t, w = "p", "Disputa por proposta, em geral feita para produtoras. A OFIR pode oferecer o show a quem for concorrer."
    v = x.get("valor_total_estimado")
    return {"id": "-".join(m.groups()), "c": cidade, "uf": x.get("uf") or "BR", "t": t, "n": titulo(x.get("description")),
            "o": f"{(x.get('orgao_nome') or '').title()}, {x.get('title') or 'edital'}", "v": v if v and v > 0 else None,
            "p": prazo, "w": w, "u": SITE + "/".join(m.groups())}


def baixar(q, pagina):
    url = API + "?" + urllib.parse.urlencode({"q": q, "tipos_documento": "edital", "ordenacao": "-data", "pagina": pagina,
                                              "tam_pagina": TAMANHO, "status": "recebendo_proposta"})
    for tentativa in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Radar-OFIR/1.0", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["items"]
        except Exception as e:
            print(f"Falha em '{q}' p.{pagina}: {e}", file=sys.stderr)
            if tentativa == 2:
                raise
            time.sleep(10 * (tentativa + 1))


def fim(o):
    return datetime.fromisoformat(o["p"]).replace(tzinfo=BRT)


def juntar(antigos, achados, agora):
    """Une a lista antiga com a nova. Devolve (itens, novos)."""
    hoje, ant, final, novos = agora.date().isoformat(), {o["id"]: o for o in antigos}, {}, []
    for o in achados:
        o = {**o, "visto": hoje}
        a = ant.get(o["id"])
        if a and a.get("revisado"):  # mantém o texto escrito à mão
            o = {**o, **{k: a[k] for k in ("c", "t", "n", "o", "w", "revisado") if k in a}}
        if not a:
            novos.append(o["id"])
        final[o["id"]] = o
    for i, a in ant.items():
        if i in final:
            continue
        visto = a.get("visto")
        if a.get("manual") or (visto and (agora.date() - datetime.fromisoformat(visto).date()).days <= SUMIU_DIAS):
            final[i] = a
    itens, vistos = [], set()
    # o mesmo edital às vezes é publicado duas vezes pelo mesmo órgão
    for o in sorted(final.values(), key=lambda o: (not o.get("revisado"), o["p"])):
        chave = (o["u"].split("/")[-3], norm(o["n"])[:80])
        if fim(o) > agora and (o.get("manual") or chave not in vistos):
            vistos.add(chave)
            itens.append(o)
    itens.sort(key=lambda o: o["p"])
    ids = {o["id"] for o in itens}
    return itens, [i for i in novos if i in ids]


def limpo(s):  # texto de terceiros: nada de marcação nem menções
    return re.sub(r"[@\[\]<>`*_#|\\]", " ", str(s)).strip()


def linha(o):
    v = f"R$ {o['v']:,.0f}".replace(",", ".") if o["v"] else "valor no edital"
    return f"- **{limpo(o['c'])}/{limpo(o['uf'])}**, até {fim(o):%d/%m/%Y}, {v}: [{limpo(o['n'])}]({o['u']})"


def aviso(itens, novos, agora):
    nv = [o for o in itens if o["id"] in novos]
    fecha = [o for o in itens if (fim(o).date() - agora.date()).days in (1, 7)]
    partes = []
    for nome, lista in (("Inscrição direta", [o for o in nv if o["t"] == "d"]), ("Locais e regionais", [o for o in nv if o["t"] == "r"]),
                        ("Via produtora", [o for o in nv if o["t"] == "p"]), ("Fecham amanhã ou em 7 dias", fecha)):
        if lista:
            partes.append(f"## {nome}\n" + "\n".join(map(linha, lista[:20])) + (f"\n\nE mais {len(lista) - 20} no radar." if len(lista) > 20 else ""))
    return "\n\n".join(partes)


def main():
    agora = datetime.now(BRT)
    with open("dados.json", encoding="utf-8") as f:
        dados = json.load(f)
    achados = {}
    for q in BUSCAS:
        for pagina in range(1, PAGINAS + 1):
            itens = baixar(q, pagina)
            for x in itens:
                o = converter(x)
                if o:
                    achados[o["id"]] = o
            time.sleep(1)
            if len(itens) < TAMANHO:
                break
    if not achados:
        sys.exit("O PNCP não devolveu nada que sirva. A lista antiga foi mantida.")
    itens, novos = juntar(dados["itens"], achados.values(), agora)
    with open("dados.json", "w", encoding="utf-8") as f:
        json.dump({"atualizado": agora.isoformat(timespec="minutes"), "itens": itens}, f, ensure_ascii=False, indent=1)
    texto = aviso(itens, novos, agora)
    if texto:
        with open("aviso.md", "w", encoding="utf-8") as f:
            f.write(f"@{os.environ.get('DONO', '')}\n\n{texto}\n" if os.environ.get("DONO") else texto + "\n")
    print(f"{len(itens)} abertas, {len(novos)} novas.")


if __name__ == "__main__":
    main()
