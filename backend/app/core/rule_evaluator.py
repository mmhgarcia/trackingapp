from simpleeval import simple_eval


class DictWrapper:
    def __init__(self, data: dict):
        self._data = data

    def __getattr__(self, name):
        if name in self._data:
            val = self._data[name]
            if isinstance(val, dict):
                return DictWrapper(val)
            return val
        raise AttributeError(name)

    def __len__(self):
        return len(self._data)


def evaluar_regla(expresion: str, contexto: dict) -> bool:
    funciones = {
        "len": len,
        "str": str,
        "int": int,
        "float": float,
        "all": all,
        "any": any,
    }

    nombres = {
        "true": True,
        "false": False,
    }
    for key, val in contexto.items():
        if isinstance(val, dict):
            nombres[key] = DictWrapper(val)
        elif isinstance(val, (list, tuple)):
            nombres[key] = list(val)
        else:
            nombres[key] = val

    return bool(simple_eval(expresion, names=nombres, functions=funciones))
