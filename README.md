# Radar OFIR

Editais, credenciamentos e licitações de show para a OFIR REC.

- `buscar.py` consulta o PNCP e atualiza `dados.json`.
- `.github/workflows/radar.yml` roda a busca todo dia às 6h23 e abre uma issue quando há novidade ou prazo perto. O GitHub manda a issue por e-mail.
- `index.html` é a página do radar.

Para rodar na hora: **Actions > Atualizar radar > Run workflow**.

Editais fora do PNCP (Ambev, Funarte e outros) são incluídos à mão em `dados.json`, com `"manual": true`.
Itens com `"revisado": true` mantêm o texto escrito à mão.
As anotações feitas na página ficam só no aparelho de quem escreveu.
