import pytest
from app.core.rule_evaluator import evaluar_regla


class TestReglasSimples:
    def test_numero_mayor_que(self):
        ctx = {"metadatos": {"monto": 100}}
        assert evaluar_regla("metadatos.monto > 50", ctx) is True
        assert evaluar_regla("metadatos.monto > 200", ctx) is False

    def test_numero_menor_igual(self):
        ctx = {"metadatos": {"monto": 100}}
        assert evaluar_regla("metadatos.monto <= 100", ctx) is True
        assert evaluar_regla("metadatos.monto < 50", ctx) is False

    def test_string_igualdad(self):
        ctx = {"metadatos": {"tipo": "pyme"}}
        assert evaluar_regla("metadatos.tipo == 'pyme'", ctx) is True
        assert evaluar_regla("metadatos.tipo == 'corporativo'", ctx) is False

    def test_string_desigualdad(self):
        ctx = {"metadatos": {"tipo": "pyme"}}
        assert evaluar_regla("metadatos.tipo != 'corporativo'", ctx) is True

    def test_and_logico(self):
        ctx = {"metadatos": {"monto": 100, "tipo": "pyme"}}
        expr = "metadatos.monto > 50 and metadatos.tipo == 'pyme'"
        assert evaluar_regla(expr, ctx) is True

    def test_or_logico(self):
        ctx = {"metadatos": {"monto": 10, "tipo": "pyme"}}
        expr = "metadatos.monto > 50 or metadatos.tipo == 'pyme'"
        assert evaluar_regla(expr, ctx) is True
        expr2 = "metadatos.monto > 50 or metadatos.tipo == 'corporativo'"
        assert evaluar_regla(expr2, ctx) is False

    def test_combined_and_or(self):
        ctx = {"metadatos": {"monto": 60000, "tipo": "pyme"}}
        expr = "metadatos.monto > 50000 or metadatos.tipo == 'corporativo'"
        assert evaluar_regla(expr, ctx) is True

    def test_negative(self):
        ctx = {"metadatos": {"monto": 30000, "tipo": "pyme"}}
        expr = "metadatos.monto > 50000 or metadatos.tipo == 'corporativo'"
        assert evaluar_regla(expr, ctx) is False

    def test_con_listas(self):
        ctx = {"contenido": {"productos": [{"precio": 100}]}}
        assert evaluar_regla("len(contenido.productos) > 0", ctx) is True
        assert evaluar_regla("len(contenido.productos) == 0", ctx) is False

    def test_contexto_limitado(self):
        ctx = {"metadatos": {"x": 1}}
        with pytest.raises(Exception):
            evaluar_regla("__import__('os')", ctx)

    def test_valor_booleano(self):
        ctx = {"metadatos": {"activo": True, "visible": False}}
        assert evaluar_regla("metadatos.activo == True", ctx) is True
        assert evaluar_regla("metadatos.visible == True", ctx) is False
