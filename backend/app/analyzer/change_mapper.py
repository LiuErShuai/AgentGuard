from collections import defaultdict
from heapq import heappop, heappush

from app.analyzer.types import CodeSymbol
from app.git.diff_parser import preview_hunks

EVIDENCE_PER_SYMBOL = 32
MAX_EVIDENCE_LINES = 2000


def map_diff_to_symbols(patch: str, old: list[CodeSymbol], new: list[CodeSymbol]):
    hunks, preview_truncated = preview_hunks(patch)
    by_side: dict[str, list[tuple[int, str]]] = {"base": [], "target": []}
    omitted = preview_truncated or any(not hunk.complete for hunk in hunks)
    for hunk in hunks:
        for line in hunk.lines:
            if line.type == "deletion" and line.old_line_number is not None:
                by_side["base"].append((line.old_line_number, hunk.header))
            if line.type == "addition" and line.new_line_number is not None:
                by_side["target"].append((line.new_line_number, hunk.header))
    evidence = defaultdict(list)
    for side, symbols in (("base", old), ("target", new)):
        ordered = sorted(
            symbols, key=lambda symbol: (symbol.start_line, symbol.local_key)
        )
        by_key = {symbol.symbol_key: symbol for symbol in symbols}
        index = 0
        heap = []
        lines = sorted(by_side[side])
        omitted |= len(lines) > MAX_EVIDENCE_LINES
        for line, header in lines[:MAX_EVIDENCE_LINES]:
            while index < len(ordered) and ordered[index].start_line <= line:
                symbol = ordered[index]
                heappush(
                    heap,
                    (
                        symbol.end_line - symbol.start_line,
                        -symbol.local_key.count("/"),
                        -symbol.start_line,
                        symbol.symbol_key,
                        symbol.end_line,
                    ),
                )
                index += 1
            while heap and heap[0][-1] < line:
                heappop(heap)
            if not heap:
                continue
            owner = heap[0][3]
            parent = by_key[owner].parent_symbol_key
            parents = []
            while parent:
                parents.append(parent)
                parent = by_key[parent].parent_symbol_key
            key = (side, owner)
            if len(evidence[key]) < EVIDENCE_PER_SYMBOL:
                evidence[key].append(
                    {
                        "side": side,
                        "line_number": line,
                        "hunk_header": header,
                        "symbol_key": owner,
                        "parent_symbol_keys": parents,
                    }
                )
            else:
                omitted = True
    return evidence, omitted
