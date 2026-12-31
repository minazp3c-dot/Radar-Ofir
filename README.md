# Radar OFIR

Editais, credenciamentos e licitações de show para a OFIR REC.

- `buscar.py` consulta o PNCP e atualiza `dados.json`.
- `.github/workflows/radar.yml` roda a busca quando acionado. Hoje falha, porque o PNCP não responde às conexões que vêm do GitHub; por isso o horário diário está desligado.
- `index.html` é a página do radar. Ela mesma consulta o PNCP ao ser aberta e guarda o resultado por 3 horas no navegador.

Para rodar na hora: **Actions > Atualizar radar > Run workflow**.

Editais fora do PNCP (Ambev, Funarte e outros) são incluídos à mão em `dados.json`, com `"manual": true`.
Itens com `"revisado": true` mantêm o texto escrito à mão.
As anotações feitas na página ficam só no aparelho de quem escreveu.
