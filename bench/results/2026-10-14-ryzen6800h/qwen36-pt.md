No Linux, um **processo** é uma execução independente com seu próprio espaço de memória, variáveis e recursos. Uma **thread** é uma unidade de execução leve que vive dentro de um processo, compartilhando memória e recursos com as outras threads daquele mesmo processo.

**Analogia:** Imagine um restaurante. Cada **processo** equivale a uma filial diferente: tem sua própria cozinha, estoque, funcionários e caixa. Se uma filial fecha, as outras não são afetadas. Já as **threads** são como os cozinheiros dentro da mesma cozinha: compartilham fogões, ingredientes e espaço, mas cada um cuida de um prato diferente ao mesmo tempo. Se um cozinheiro para, os outros continuam trabalhando normalmente.

Em resumo: processos são isolados e mais pesados; threads são leves, compartilham recursos e cooperam dentro de um único processo.
