import json
from grid import Filter, Pattern


class DataLoader:
    """data.json 로드 및 스키마 검증"""

    def __init__(self, path):
        self.path = path

    def load(self):
        """
        반환:
          filters: {size(int) -> {"Cross": Filter, "X": Filter}}
          patterns: [Pattern, ...]
          errors: [(case_id, reason), ...]   # 스키마 오류 케이스
        """
        with open(self.path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        filters = self._load_filters(raw.get("filters", {}))
        patterns, errors = self._load_patterns(raw.get("patterns", {}))
        return filters, patterns, errors

    def _load_filters(self, raw_filters):
        result = {}
        for size_key, labeled in raw_filters.items():
            size = self._parse_size_key(size_key)
            if size is None:
                continue
            bucket = {}
            for label_key, rows in labeled.items():
                label = Filter.normalize_label(label_key)
                if label is None:
                    continue
                bucket[label] = Filter.from_rows(rows, label=label)
            result[size] = bucket
        return result

    def _load_patterns(self, raw_patterns):
        patterns = []
        errors = []
        for case_id, body in raw_patterns.items():
            try:
                rows = body["input"]
                expected = Filter.normalize_label(body.get("expected"))
                size = self._extract_size_from_case_id(case_id)
                if size is None or len(rows) != size:
                    errors.append((case_id, "크기 불일치 또는 키 파싱 실패"))
                    continue
                for row in rows:
                    if len(row) != size:
                        errors.append((case_id, "행 길이 불일치"))
                        break
                else:
                    patterns.append(Pattern.from_rows(rows, expected=expected, case_id=case_id))
            except (KeyError, TypeError) as e:
                errors.append((case_id, f"스키마 오류: {e}"))
        return patterns, errors

    @staticmethod
    def _parse_size_key(key):
        """'size_5' -> 5"""
        parts = key.split("_")
        if len(parts) >= 2 and parts[0] == "size":
            try:
                return int(parts[1])
            except ValueError:
                return None
        return None

    @staticmethod
    def _extract_size_from_case_id(case_id):
        """'size_5_1' -> 5"""
        parts = case_id.split("_")
        if len(parts) >= 3 and parts[0] == "size":
            try:
                return int(parts[1])
            except ValueError:
                return None
        return None
