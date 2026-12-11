import json
import os

PASTA = os.path.dirname(os.path.abspath(__file__))
PASTA_SAVES = os.path.join(PASTA, "saves")
NUM_SLOTS = 3


def caminho_slot(numero):
    return os.path.join(PASTA_SAVES, f"slot_{numero}.json")


def slot_existe(numero):
    return os.path.isfile(caminho_slot(numero))


def salvar(numero, dados):
    os.makedirs(PASTA_SAVES, exist_ok=True)
    with open(caminho_slot(numero), "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, indent=4, ensure_ascii=False)


def carregar(numero):
    if not slot_existe(numero):
        return None
    try:
        with open(caminho_slot(numero), "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except (json.JSONDecodeError, OSError):
        return None


def apagar(numero):
    if slot_existe(numero):
        os.remove(caminho_slot(numero))
