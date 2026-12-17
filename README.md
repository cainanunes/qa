# qa

Testes visuais do [caina.design](https://caina.design) em navegadores reais, em máquinas limpas do GitHub Actions.

⚠️ Repositório público. Só entra aqui o que já foi publicado. Design não lançado, código-fonte e dado pessoal ficam fora.

- `sites/`: builds de produção já publicados. `broken` é o commit `8493897`, com o ícone fino na aba do Safari. `fixed` é o `9dabec0`.
- `scripts/capture_tab.py`: serve o build, abre duas abas e fotografa a tela.
- `scripts/detect_favicon.py`: diz qual desenho do ícone apareceu, ou se declara inconclusivo.
- `fixtures/`: recortes reais que testam o detector a cada rodada.

As fontes em `sites/*/fonts` seguem a licença OFL, incluída nas pastas.
