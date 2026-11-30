"""Carrega e valida tudo de data/. Junta todos os erros antes de falhar."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, TypeAdapter, ValidationError

from .models import Creator, Game, Impresso, Text, TextList

# Dados pessoais que nunca entram no site (docs: Privacidade e LGPD)
CAMPOS_PROIBIDOS = {
    "telefone", "phone", "celular", "whatsapp", "endereco", "address", "cpf", "rg", "cep",
}  # fmt: skip


class DataError(Exception):
    """Um ou mais erros nos arquivos de data/."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


@dataclass
class SiteData:
    creator: Creator
    games: list[Game]  # ordenados por `order`, depois título
    impressos: list[Impresso]
    warnings: list[str] = field(default_factory=list)

    def game(self, slug: str) -> Game:
        return next(g for g in self.games if g.slug == slug)


def _read_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _chaves(obj: Any, prefixo: str = "") -> Iterator[str]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            caminho = f"{prefixo}.{k}" if prefixo else str(k)
            yield caminho
            yield from _chaves(v, caminho)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _chaves(v, f"{prefixo}[{i}]")


def _proibidos(raw: Any) -> list[str]:
    return [c for c in _chaves(raw) if c.rsplit(".", 1)[-1].lower() in CAMPOS_PROIBIDOS]


def _fmt(e: ValidationError) -> list[str]:
    out = []
    for err in e.errors():
        loc = ".".join(str(p) for p in err["loc"]) or "(raiz)"
        msg = err["msg"].removeprefix("Value error, ")
        out.append(f"{loc}: {msg}")
    return out


def _sem_ingles(obj: BaseModel, prefixo: str = "") -> Iterator[str]:
    """Caminhos de textos bilíngues sem `en` (aviso, não erro)."""
    if isinstance(obj, Text | TextList):
        if obj.en is None:
            yield prefixo
        elif isinstance(obj, TextList) and len(obj.en) != len(obj.pt):
            yield f"{prefixo} (listas pt/en com tamanhos diferentes)"
        return
    for nome in type(obj).model_fields:
        valor = getattr(obj, nome)
        caminho = f"{prefixo}.{nome}" if prefixo else nome
        itens = valor if isinstance(valor, list) else [valor]
        for i, item in enumerate(itens):
            if isinstance(item, BaseModel):
                sub = f"{caminho}[{i}]" if isinstance(valor, list) else caminho
                yield from _sem_ingles(item, sub)


def load(root: Path) -> SiteData:
    """Lê data/ a partir da raiz do repositório. Levanta DataError com todos os problemas."""
    root = Path(root)
    data_dir = root / "data"
    ctx = {"root": root}
    errors: list[str] = []
    warnings: list[str] = []

    def validar(rel: str, raw: Any, modelo: Any) -> Any:
        if bad := _proibidos(raw):
            errors.extend(f"{rel}: campo proibido (dado pessoal): {c}" for c in bad)
            return None
        try:
            return TypeAdapter(modelo).validate_python(raw, context=ctx)
        except ValidationError as e:
            errors.extend(f"{rel}: {m}" for m in _fmt(e))
            return None

    def ler(path: Path) -> Any:
        try:
            return _read_yaml(path)
        except FileNotFoundError:
            errors.append(f"{path.relative_to(root)}: arquivo não encontrado")
        except yaml.YAMLError as e:
            errors.append(f"{path.relative_to(root)}: YAML inválido: {e}")
        return None

    creator = validar("data/creator.yaml", ler(data_dir / "creator.yaml"), Creator)

    games: list[Game] = []
    for path in sorted((data_dir / "games").glob("*.yaml")):
        rel = str(path.relative_to(root))
        game = validar(rel, ler(path), Game)
        if game is None:
            continue
        if game.slug != path.stem:
            errors.append(f"{rel}: slug {game.slug!r} diferente do nome do arquivo")
        games.append(game)
    if not games and not any("data/games/" in e for e in errors):
        errors.append("data/games/: nenhum jogo encontrado")

    vistos: set[str] = set()
    for g in games:
        if g.slug in vistos:
            errors.append(f"data/games/: slug repetido {g.slug!r}")
        vistos.add(g.slug)

    raw_impressos = ler(data_dir / "impressos.yaml")
    impressos = validar("data/impressos.yaml", raw_impressos or [], list[Impresso]) or []
    for imp in impressos:
        # Contrato com o SEB (ADR-0005): QR impresso nunca pode apontar para jogo inexistente
        if imp.slug not in vistos:
            errors.append(
                f"data/impressos.yaml: slug {imp.slug!r} tem QR impresso mas não tem "
                f"data/games/{imp.slug}.yaml (renomear/remover jogo impresso é proibido)"
            )
    if len({i.slug for i in impressos}) != len(impressos):
        errors.append("data/impressos.yaml: slug repetido")

    if errors:
        raise DataError(errors)

    if creator is None:  # inalcançável: sem creator, `errors` não estaria vazio
        raise DataError(["data/creator.yaml: não carregado"])
    warnings += [f"data/creator.yaml: sem tradução en em {c}" for c in _sem_ingles(creator)]
    for g in games:
        warnings += [f"data/games/{g.slug}.yaml: sem tradução en em {c}" for c in _sem_ingles(g)]

    games.sort(key=lambda g: (g.order, g.title.lower()))
    return SiteData(creator=creator, games=games, impressos=impressos, warnings=warnings)
