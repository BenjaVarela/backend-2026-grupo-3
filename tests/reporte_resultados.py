import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

NIVELES = {"unit": "Unitarias", "integration": "Integración", "e2e": "E2E"}


def resumir_junit(ruta: Path) -> str:
    resultados = {nivel: Counter() for nivel in (*NIVELES, "otros")}
    for caso in ElementTree.parse(ruta).iter("testcase"):
        componentes = caso.get("classname", "").split(".")
        nivel = next((nivel for nivel in NIVELES if nivel in componentes), "otros")
        estado = next(
            (etiqueta for etiqueta in ("error", "failure", "skipped") if caso.find(etiqueta) is not None), "ok"
        )
        resultados[nivel][estado] += 1

    lineas = [
        "## Resultados de pruebas por nivel",
        "",
        "| Nivel | Aprobadas | Fallidas | Errores | Omitidas |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for nivel, conteo in resultados.items():
        if nivel != "otros" or conteo:
            nombre = NIVELES.get(nivel, "Sin nivel identificado")
            cantidades = " | ".join(str(conteo[estado]) for estado in ("ok", "failure", "error", "skipped"))
            lineas.append(f"| {nombre} | {cantidades} |")
    return "\n".join(lineas)


if __name__ == "__main__":
    print(resumir_junit(Path(sys.argv[1])))
