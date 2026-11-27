# techdragons-site

Código do site do estúdio **TechDragons** — <https://techdragons.dev.br>.

Estúdio independente brasileiro de jogos. O site reúne a home do estúdio, as páginas dos jogos, a página das mídias físicas (`/c`), o press kit e o contato.

## Status
Página provisória no ar. O gerador estático (Python + Jinja2) está em desenvolvimento.

## Estrutura
- `static/` — arquivos servidos como estão (página provisória, ícones, `CNAME`)
- `assets/` — imagens-fonte originais (marca e jogos)
- `tools/` — scripts avulsos (vetorização do logo, ícone)
- `.github/workflows/deploy.yml` — publica no GitHub Pages

## Licença
- Código: [MIT](LICENSE)
- Logos, artes, imagens dos jogos e ícones: **todos os direitos reservados** — ver [LICENSE-ASSETS.md](LICENSE-ASSETS.md)
