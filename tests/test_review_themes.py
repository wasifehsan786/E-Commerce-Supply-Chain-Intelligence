from analysis.review_themes import tag


def test_not_received():
    assert tag("Até hoje não recebi o produto")["Not received yet"]


def test_unrelated_ainda_nao_is_not_not_received():
    assert not tag("Ainda não testei, mas parece bom")["Not received yet"]


def test_wrong_item_and_damage():
    t = tag("Veio outro produto e a caixa estava amassada")
    assert t["Wrong or different item"] and t["Damaged or defective"]


def test_accents_are_ignored():
    assert tag("O pedido está atrasado")["Late or slow"]
