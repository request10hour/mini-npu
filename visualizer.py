"""Mini NPU Simulator — GUI 시각화 도구

tkinter 기반. 격자 크기 선택, 클릭으로 1/0 토글,
Cross/X 필터 overlay 색상 표시, 실시간 MAC 점수 계산.

기존 파일(grid.py, mac.py)은 import만 하며 수정하지 않는다.
"""

import tkinter as tk
from tkinter import ttk

from grid import Grid
from mac import MAC


SIZES = [3, 5, 13, 25]
EPS = 1e-9

# 크기별 셀 픽셀 크기 (grid가 커질수록 작게)
CELL_PX = {3: 50, 5: 40, 13: 20, 25: 12}

# overlay 색상
COLOR_BG = "white"
COLOR_ON = "#2c3e50"          # 패턴이 1인 셀 (plain 모드)
COLOR_MATCH = "#2ecc71"       # 패턴 1 & 필터 1 (일치)
COLOR_FILTER_ONLY = "#f5b7b1" # 필터는 1인데 패턴 0 (누락)
COLOR_PATTERN_ONLY = "#aed6f1"# 패턴은 1인데 필터 0 (불필요)
COLOR_GRID_LINE = "#bdc3c7"


def make_cross(n):
    m = n // 2
    return [[1 if r == m or c == m else 0 for c in range(n)] for r in range(n)]


def make_x(n):
    return [[1 if r == c or r + c == n - 1 else 0 for c in range(n)] for r in range(n)]


class VisualizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Mini NPU Visualizer")
        self.size = 5
        self.pattern = [[0] * self.size for _ in range(self.size)]

        self._build_controls()
        self._build_grids()
        self._build_legend()
        self._build_scores()
        self._render_all()

    # ------------------------------------------------------------------ UI
    def _build_controls(self):
        top = tk.Frame(self.root)
        top.pack(pady=10)

        tk.Label(top, text="격자 크기:").pack(side=tk.LEFT)
        self.size_var = tk.StringVar(value=str(self.size))
        combo = ttk.Combobox(
            top,
            textvariable=self.size_var,
            values=[str(s) for s in SIZES],
            width=5,
            state="readonly",
        )
        combo.pack(side=tk.LEFT, padx=5)
        combo.bind("<<ComboboxSelected>>", self._on_size_change)

        tk.Button(top, text="Clear", command=self._clear).pack(side=tk.LEFT, padx=10)
        tk.Button(top, text="Fill Cross", command=lambda: self._load(make_cross)).pack(side=tk.LEFT)
        tk.Button(top, text="Fill X", command=lambda: self._load(make_x)).pack(side=tk.LEFT, padx=5)

    def _build_grids(self):
        self.grids_frame = tk.Frame(self.root)
        self.grids_frame.pack(padx=10, pady=10)

        tk.Label(self.grids_frame, text="입력 패턴 (클릭으로 토글)", font=("Arial", 11, "bold")).grid(row=0, column=0, pady=(0, 5))
        tk.Label(self.grids_frame, text="Cross 필터 overlay", font=("Arial", 11, "bold")).grid(row=0, column=1, pady=(0, 5))
        tk.Label(self.grids_frame, text="X 필터 overlay", font=("Arial", 11, "bold")).grid(row=0, column=2, pady=(0, 5))

        self.pattern_canvas = tk.Canvas(self.grids_frame, highlightthickness=1, highlightbackground="#7f8c8d")
        self.pattern_canvas.grid(row=1, column=0, padx=10)
        self.pattern_canvas.bind("<Button-1>", self._on_click)

        self.cross_canvas = tk.Canvas(self.grids_frame, highlightthickness=1, highlightbackground="#7f8c8d")
        self.cross_canvas.grid(row=1, column=1, padx=10)

        self.x_canvas = tk.Canvas(self.grids_frame, highlightthickness=1, highlightbackground="#7f8c8d")
        self.x_canvas.grid(row=1, column=2, padx=10)

        self._resize_canvases()

    def _build_legend(self):
        legend = tk.Frame(self.root)
        legend.pack(pady=(0, 5))
        items = [
            (COLOR_MATCH, "일치 (패턴 1 & 필터 1 → MAC 점수 기여)"),
            (COLOR_FILTER_ONLY, "누락 (필터가 기대하는 1이 패턴에 없음)"),
            (COLOR_PATTERN_ONLY, "초과 (패턴에 1이 있지만 필터는 0)"),
        ]
        for color, text in items:
            tk.Label(legend, width=2, bg=color, relief="solid", borderwidth=1).pack(side=tk.LEFT, padx=(10, 3))
            tk.Label(legend, text=text, font=("Arial", 10)).pack(side=tk.LEFT)

    def _build_scores(self):
        bottom = tk.Frame(self.root)
        bottom.pack(pady=10)
        self.score_label = tk.Label(bottom, text="", font=("Arial", 14, "bold"))
        self.score_label.pack()

    # -------------------------------------------------------------- events
    def _on_size_change(self, event):
        self.size = int(self.size_var.get())
        self.pattern = [[0] * self.size for _ in range(self.size)]
        self._resize_canvases()
        self._render_all()

    def _on_click(self, event):
        px = CELL_PX[self.size]
        c = event.x // px
        r = event.y // px
        if 0 <= r < self.size and 0 <= c < self.size:
            self.pattern[r][c] = 1 - self.pattern[r][c]
            self._render_all()

    def _clear(self):
        self.pattern = [[0] * self.size for _ in range(self.size)]
        self._render_all()

    def _load(self, gen_fn):
        self.pattern = gen_fn(self.size)
        self._render_all()

    # ------------------------------------------------------------ render
    def _resize_canvases(self):
        total = CELL_PX[self.size] * self.size
        for canvas in (self.pattern_canvas, self.cross_canvas, self.x_canvas):
            canvas.config(width=total, height=total)

    def _render_all(self):
        cross_f = make_cross(self.size)
        x_f = make_x(self.size)

        self._draw_plain(self.pattern_canvas, self.pattern)
        self._draw_overlay(self.cross_canvas, self.pattern, cross_f)
        self._draw_overlay(self.x_canvas, self.pattern, x_f)

        # MAC 점수 계산 (기존 MAC 클래스 재사용)
        p_grid = Grid.from_rows(self.pattern)
        cross_grid = Grid.from_rows(cross_f)
        x_grid = Grid.from_rows(x_f)
        score_cross = MAC.compute(p_grid, cross_grid)
        score_x = MAC.compute(p_grid, x_grid)

        if abs(score_cross - score_x) < EPS:
            verdict = "UNDECIDED (동점)"
            color = "#7f8c8d"
        elif score_cross > score_x:
            verdict = "Cross"
            color = "#27ae60"
        else:
            verdict = "X"
            color = "#c0392b"

        self.score_label.config(
            text=f"Cross 점수: {score_cross}    |    X 점수: {score_x}    |    판정: {verdict}",
            fg=color,
        )

    def _draw_plain(self, canvas, pattern):
        canvas.delete("all")
        px = CELL_PX[self.size]
        for r in range(self.size):
            for c in range(self.size):
                fill = COLOR_ON if pattern[r][c] == 1 else COLOR_BG
                canvas.create_rectangle(
                    c * px, r * px, (c + 1) * px, (r + 1) * px,
                    fill=fill, outline=COLOR_GRID_LINE,
                )

    def _draw_overlay(self, canvas, pattern, filt):
        canvas.delete("all")
        px = CELL_PX[self.size]
        for r in range(self.size):
            for c in range(self.size):
                p = pattern[r][c]
                f = filt[r][c]
                if p == 1 and f == 1:
                    fill = COLOR_MATCH
                elif p == 0 and f == 1:
                    fill = COLOR_FILTER_ONLY
                elif p == 1 and f == 0:
                    fill = COLOR_PATTERN_ONLY
                else:
                    fill = COLOR_BG
                canvas.create_rectangle(
                    c * px, r * px, (c + 1) * px, (r + 1) * px,
                    fill=fill, outline=COLOR_GRID_LINE,
                )


def main():
    root = tk.Tk()
    VisualizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
