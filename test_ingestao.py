from ingestao import separar_artigos


def test_numero_partido_nao_sobrescreve_outro_artigo():
    artigos = separar_artigos(["Art. 5º Definições:", "I - dado pessoal;", "Art. 5 7. (VETADO)."])
    assert artigos == {"5": ["Art. 5º Definições:", "I - dado pessoal;"],
                       "57": ["Art. 57. (VETADO)."]}
