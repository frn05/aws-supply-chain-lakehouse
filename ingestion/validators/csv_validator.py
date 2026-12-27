"""Validação estrutural de CSVs contra os contratos, em streaming."""

import csv
from pathlib import Path

from ingestion.sources.contracts import Table


class ValidationError(ValueError):
    """Arquivo que não respeita o contrato."""


def validate_csv(path: Path, table: Table) -> int:
    """Confere cabeçalho e número de colunas e devolve a quantidade de registros."""
    if not path.is_file():
        raise ValidationError(f"{path}: arquivo não encontrado")
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            header = next(reader, [])
            if tuple(header) != table.columns:
                raise ValidationError(f"{path.name}: cabeçalho diferente do contrato: {header}")
            count = 0
            for count, row in enumerate(reader, start=1):
                if len(row) != len(table.columns):
                    raise ValidationError(
                        f"{path.name}: registro {count} tem {len(row)} colunas, "
                        f"esperado {len(table.columns)}"
                    )
    except (csv.Error, UnicodeDecodeError) as error:
        raise ValidationError(f"{path.name}: CSV inválido ({error})") from error
    if count == 0:
        raise ValidationError(f"{path.name}: arquivo sem linhas de dados")
    return count
