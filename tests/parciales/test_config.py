import pytest

from servicio import config


def test_entorno_por_omision_es_desarrollo(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    assert config.entorno() == "desarrollo"


def test_entorno_toma_el_valor_de_la_variable(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    assert config.entorno() == "produccion"


def test_sin_clave_el_modelo_no_esta_configurado(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert config.modelo_configurado() is False


def test_con_clave_el_modelo_esta_configurado(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-ficticia")
    assert config.modelo_configurado() is True


def test_clave_vacia_cuenta_como_ausente(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert config.modelo_configurado() is False


def test_sin_clave_pedirla_falla_nombrando_la_variable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(config.ConfiguracionIncompleta, match="GEMINI_API_KEY"):
        config.clave_modelo()


def test_contrato_configuracion(monkeypatch):
    monkeypatch.setenv("ENTORNO", "pruebas")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-ficticia")
    assert isinstance(config.entorno(), str)
    assert isinstance(config.modelo_configurado(), bool)
    assert isinstance(config.clave_modelo(), str)
    for clave in ("", None):
        if clave is None:
            monkeypatch.delenv("GEMINI_API_KEY")
        else:
            monkeypatch.setenv("GEMINI_API_KEY", clave)
        assert isinstance(config.modelo_configurado(), bool)
        with pytest.raises(config.ConfiguracionIncompleta) as error:
            config.clave_modelo()
        assert "clave-ficticia" not in str(error.value)
