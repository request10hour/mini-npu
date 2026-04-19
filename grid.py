class Grid:
    """n x n 2차원 데이터 저장소 (필터/패턴의 공통 베이스)"""

    def __init__(self, size):
        self.size = size
        self.data = [[0.0] * size for _ in range(size)]

    def get(self, r, c):
        return self.data[r][c]

    def set(self, r, c, value):
        self.data[r][c] = value

    @classmethod
    def from_rows(cls, rows):
        size = len(rows)
        g = cls(size)
        for r in range(size):
            for c in range(size):
                g.set(r, c, rows[r][c])
        return g


class Filter(Grid):
    """라벨(Cross/X)을 가진 필터"""

    def __init__(self, size, label=None):
        super().__init__(size)
        self.label = label

    @staticmethod
    def normalize_label(raw):
        """'+'/'cross' -> 'Cross', 'x' -> 'X'"""
        key = str(raw).strip().lower()
        if key in ("+", "cross"):
            return "Cross"
        if key == "x":
            return "X"
        return None

    @classmethod
    def from_rows(cls, rows, label=None):
        f = cls(len(rows), label=label)
        for r in range(f.size):
            for c in range(f.size):
                f.set(r, c, rows[r][c])
        return f


class Pattern(Grid):
    """정답 라벨(expected)과 케이스 ID를 가진 입력 패턴"""

    def __init__(self, size, expected=None, case_id=None):
        super().__init__(size)
        self.expected = expected
        self.case_id = case_id

    @classmethod
    def from_rows(cls, rows, expected=None, case_id=None):
        p = cls(len(rows), expected=expected, case_id=case_id)
        for r in range(p.size):
            for c in range(p.size):
                p.set(r, c, rows[r][c])
        return p
