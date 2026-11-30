# techdragons-site

Código do site do estúdio **TechDragons** — <https://techdragons.dev.br>.

Estúdio independente brasileiro de jogos. O site reúne a home do estúdio, as páginas dos jogos, a página das mídias físicas (`/c`), o press kit e o contato.

## Status
Página provisória no ar. O gerador estático (Python + Jinja2) está em desenvolvimento.

## Desenvolvimento
Requer [uv](https://docs.astral.sh/uv/).

```sh
uv sync                     # instala as dependências travadas no uv.lock
uv run sitecreator check    # valida os arquivos de data/
uv run sitecreator serve    # gera _site/ e serve em http://localhost:8000
uv run pytest               # testes
uv run ruff check .         # lint
```

## Estrutura
- `data/` — conteúdo do site em YAML (`creator.yaml`, `games/<slug>.yaml`, `impressos.yaml`)
- `src/sitecreator/` — gerador (modelos pydantic, validação e build com Jinja2)
- `templates/` — moldes Jinja2 (`base.html` + páginas)
- `tests/` — testes do gerador
- `static/` — arquivos servidos como estão (CSS, `count.js` do GoatCounter, fonte Rubik, ícones, `CNAME`)
- `assets/` — imagens-fonte originais (marca e jogos)
- `tools/` — scripts avulsos (vetorização do logo, ícone)
- `.github/workflows/deploy.yml` — publica no GitHub Pages

## Licença
- Código: [MIT](LICENSE)
- Logos, artes, imagens dos jogos e ícones: **todos os direitos reservados** — ver [LICENSE-ASSETS.md](LICENSE-ASSETS.md)
