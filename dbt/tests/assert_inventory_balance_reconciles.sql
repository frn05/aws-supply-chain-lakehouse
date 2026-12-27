-- Falha se saldo final != abertura + recebido - emitido + ajustes.
select *
from {{ ref('stg_inventory') }}
where closing_quantity
    <> opening_quantity + received_quantity - issued_quantity + adjusted_quantity
