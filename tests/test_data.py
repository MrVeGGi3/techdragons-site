"""Validação de data/: os dados reais passam e cada regra do Modelo de Dados pega o erro."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from sitecreator.__main__ import main
from sitecreator.data import DataError, load

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Cópia de data/ + assets/ reais num diretório temporário, para alterar à vontade."""
    shutil.copytree(ROOT / "data", tmp_path / "data")
    shutil.copytree(ROOT / "assets", tmp_path / "assets")
    return tmp_path


def _edit(path: Path, fn) -> None:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    fn(raw)
    path.write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")


def _game(repo: Path) -> Path:
    return repo / "data/games/immunition.yaml"


def _erro(repo: Path, trecho: str) -> None:
    with pytest.raises(DataError) as exc:
        load(repo)
    assert any(trecho in e for e in exc.value.errors), exc.value.errors


# --- dados reais ---------------------------------------------------------------


def test_dados_reais_validos():
    site = load(ROOT)
    assert site.creator.studio.name == "TechDragons"
    assert [g.slug for g in site.games] == ["immunition", "higeki-no-fainaru", "linxpand"]
    assert site.warnings == []


def test_cli_check(capsys):
    assert main(["--root", str(ROOT), "check"]) == 0
    assert "data/ ok" in capsys.readouterr().out


def test_cli_check_com_erro(repo: Path, capsys):
    _edit(_game(repo), lambda g: g.update(slug="Immunition"))
    assert main(["--root", str(repo), "check"]) == 1
    assert "slug inválido" in capsys.readouterr().err


# --- jogos -----------------------------------------------------------------------


@pytest.mark.parametrize("slug", ["Immunition", "immu_nition", "-immunition", "immu--nition", ""])
def test_slug_invalido(repo: Path, slug: str):
    _edit(_game(repo), lambda g: g.update(slug=slug))
    _erro(repo, "slug")


def test_slug_diferente_do_arquivo(repo: Path):
    _edit(_game(repo), lambda g: g.update(slug="immunition-final"))
    _erro(repo, "diferente do nome do arquivo")


def test_url_sem_https(repo: Path):
    _edit(_game(repo), lambda g: g["links"].update(itch="http://veggi3.itch.io/immunition-final"))
    _erro(repo, "https://")


def test_imagem_inexistente(repo: Path):
    (repo / "assets/games/immunition/cover.png").unlink()
    _erro(repo, "arquivo não encontrado: assets/games/immunition/cover.png")


def test_caminho_fora_do_repo(repo: Path):
    _edit(_game(repo), lambda g: g.update(cover="../segredo.png"))
    _erro(repo, "sem '..'")


def test_campo_desconhecido(repo: Path):
    _edit(_game(repo), lambda g: g.update(titulo="erro de digitação"))
    _erro(repo, "titulo")


def test_creditos_obrigatorios(repo: Path):
    _edit(_game(repo), lambda g: g.update(credits=[]))
    _erro(repo, "credits")


def test_lancado_sem_data(repo: Path):
    _edit(_game(repo), lambda g: [g.pop("release_year"), g.pop("release_month")])
    _erro(repo, "precisa de release_date ou release_year")


def test_plataforma_desconhecida(repo: Path):
    _edit(_game(repo), lambda g: g.update(platforms=["pc", "ps5"]))
    _erro(repo, "platforms")


def test_campo_pessoal_proibido(repo: Path):
    _edit(_game(repo), lambda g: g["credits"][0].update(telefone="11999999999"))
    _erro(repo, "campo proibido (dado pessoal): credits[0].telefone")


def test_falta_ingles_vira_aviso(repo: Path):
    _edit(_game(repo), lambda g: g["tagline"].pop("en"))
    site = load(repo)
    assert site.warnings == ["data/games/immunition.yaml: sem tradução en em tagline"]


def test_slug_repetido(repo: Path):
    shutil.copy(_game(repo), repo / "data/games/outro.yaml")
    _edit(repo / "data/games/outro.yaml", lambda g: g.update(slug="immunition"))
    _erro(repo, "slug repetido")


# --- creator -------------------------------------------------------------------


def test_email_pessoal_proibido(repo: Path):
    _edit(repo / "data/creator.yaml", lambda c: c["studio"].update(email="alguem@gmail.com"))
    _erro(repo, "studio.email deve ser @techdragons.dev.br")


def test_yaml_quebrado(repo: Path):
    (repo / "data/creator.yaml").write_text("studio: [sem fechar\n", encoding="utf-8")
    _erro(repo, "YAML inválido")


# --- contrato com o SEB (ADR-0005) ------------------------------------------------


def test_impresso_valido(repo: Path):
    (repo / "data/impressos.yaml").write_text(
        "- {slug: immunition, desde: 2027-01-15, midias: [dvd, label]}\n", encoding="utf-8"
    )
    assert [i.slug for i in load(repo).impressos] == ["immunition"]


def test_impresso_sem_jogo_quebra_o_build(repo: Path):
    (repo / "data/impressos.yaml").write_text(
        "- {slug: jogo-sumido, desde: 2027-01-15, midias: [dvd]}\n", encoding="utf-8"
    )
    _erro(repo, "'jogo-sumido' tem QR impresso")


def test_impresso_midia_desconhecida(repo: Path):
    (repo / "data/impressos.yaml").write_text(
        "- {slug: immunition, desde: 2027-01-15, midias: [vhs]}\n", encoding="utf-8"
    )
    _erro(repo, "midias")
