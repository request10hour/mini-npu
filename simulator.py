import json

from grid import Grid, Filter, Pattern
from mac import MAC
from data_loader import DataLoader


class Simulator:
    """시뮬레이터 베이스 클래스"""

    EPS = 1e-9

    def run(self):
        raise NotImplementedError

    @classmethod
    def judge(cls, score_a, score_b, label_a, label_b):
        """두 점수 비교 후 라벨 반환 (|차| < EPS 이면 UNDECIDED)"""
        if abs(score_a - score_b) < cls.EPS:
            return "UNDECIDED"
        return label_a if score_a > score_b else label_b


class UserInputSimulator(Simulator):
    """모드 1: 콘솔에서 3x3 필터 2개와 패턴 입력받아 판정"""

    SIZE = 3

    def run(self):
        print()
        self._print_section("[1] 필터 입력")
        filter_a = self._input_grid("필터 A", self.SIZE)
        print()
        filter_b = self._input_grid("필터 B", self.SIZE)

        print()
        self._print_section("[2] 패턴 입력")
        pattern = self._input_grid("패턴", self.SIZE)

        score_a = MAC.compute(pattern, filter_a)
        score_b = MAC.compute(pattern, filter_b)
        avg_ms = MAC.measure_time(pattern, filter_a, repeat=10)
        verdict = self.judge(score_a, score_b, "A", "B")

        print()
        self._print_section("[3] MAC 결과")
        print(f"A 점수: {score_a}")
        print(f"B 점수: {score_b}")
        print(f"연산 시간(평균/10회): {avg_ms:.3f} ms")
        if verdict == "UNDECIDED":
            print("판정: 판정 불가 (|A-B| < 1e-9)")
        else:
            print(f"판정: {verdict}")

    def _input_grid(self, title, size):
        """공백 구분 size줄 입력, 행 단위 재입력 유도"""
        print(f"{title} ({size}줄 입력, 공백 구분)")
        rows = []
        while len(rows) < size:
            line = input()
            tokens = line.split()
            if len(tokens) != size:
                print(f"입력 형식 오류: 각 줄에 {size}개의 숫자를 공백으로 구분해 입력하세요.")
                continue
            try:
                row = [float(t) for t in tokens]
            except ValueError:
                print("입력 형식 오류: 숫자만 입력하세요.")
                continue
            rows.append(row)
        return Grid.from_rows(rows)

    @staticmethod
    def _print_section(title):
        line = "#" + "-" * 41
        print(line)
        print(f"# {title}")
        print(line)


class JsonSimulator(Simulator):
    """모드 2: data.json 일괄 분석"""

    PERF_SIZES = [3, 5, 13, 25]

    def __init__(self, path):
        self.path = path

    def run(self):
        print()
        self._print_section("[1] 필터 로드")
        try:
            loader = DataLoader(self.path)
            filters, patterns, load_errors = loader.load()
        except FileNotFoundError:
            print(f"data.json을 찾을 수 없습니다: {self.path}")
            return
        except json.JSONDecodeError as e:
            print(f"data.json 파싱 실패: {e}")
            return

        for size in sorted(filters.keys()):
            labels = filters[size]
            if "Cross" in labels and "X" in labels:
                print(f"✓ size_{size} 필터 로드 완료 (Cross, X)")
            else:
                missing = {"Cross", "X"} - set(labels.keys())
                print(f"✗ size_{size} 필터 불완전 (누락: {missing})")

        print()
        self._print_section("[2] 패턴 분석 (라벨 정규화 적용)")
        results = []
        for case_id, reason in load_errors:
            print(f"--- {case_id} ---")
            print(f"FAIL: {reason}")
            results.append({"case_id": case_id, "pass": False, "reason": reason})
        for p in patterns:
            print(f"--- {p.case_id} ---")
            results.append(self._process_case(p, filters))

        print()
        self._print_section("[3] 성능 분석 (평균/10회)")
        self._performance_report(filters)

        print()
        self._print_section("[4] 결과 요약")
        total = len(results)
        passed = sum(1 for r in results if r["pass"])
        failed = total - passed
        print(f"총 테스트: {total}개")
        print(f"통과: {passed}개")
        print(f"실패: {failed}개")
        if failed > 0:
            print()
            print("실패 케이스:")
            for r in results:
                if not r["pass"]:
                    print(f"- {r['case_id']}: {r['reason']}")

    def _process_case(self, pattern, filters):
        size = pattern.size
        if size not in filters or "Cross" not in filters[size] or "X" not in filters[size]:
            reason = f"size_{size} 필터 없음 또는 Cross/X 누락"
            print(f"FAIL: {reason}")
            return {"case_id": pattern.case_id, "pass": False, "reason": reason}

        cross_filter = filters[size]["Cross"]
        x_filter = filters[size]["X"]
        score_cross = MAC.compute(pattern, cross_filter)
        score_x = MAC.compute(pattern, x_filter)
        verdict = self.judge(score_cross, score_x, "Cross", "X")

        print(f"Cross 점수: {score_cross}")
        print(f"X 점수: {score_x}")

        if verdict == "UNDECIDED":
            print(f"판정: UNDECIDED | expected: {pattern.expected} | FAIL (동점 규칙)")
            return {
                "case_id": pattern.case_id,
                "pass": False,
                "reason": "동점(UNDECIDED) 처리 규칙에 따라 FAIL",
            }

        passed = (verdict == pattern.expected)
        label = "PASS" if passed else "FAIL"
        print(f"판정: {verdict} | expected: {pattern.expected} | {label}")
        reason = None if passed else f"판정({verdict}) ≠ expected({pattern.expected})"
        return {"case_id": pattern.case_id, "pass": passed, "reason": reason}

    def _performance_report(self, filters):
        print(f"{'크기':<8}{'평균 시간(ms)':<18}{'연산 횟수'}")
        print("-" * 37)
        for n in self.PERF_SIZES:
            if n not in filters or "Cross" not in filters[n]:
                print(f"{n}×{n:<5} (필터 없음)")
                continue
            f = filters[n]["Cross"]
            avg_ms = MAC.measure_time(f, f, repeat=10)
            size_str = f"{n}×{n}"
            print(f"{size_str:<8}{avg_ms:<18.3f}{n * n}")

    @staticmethod
    def _print_section(title):
        line = "#" + "-" * 41
        print(line)
        print(f"# {title}")
        print(line)
