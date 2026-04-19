import time


class MAC:
    """Multiply-Accumulate 연산 (이중 반복문, 외부 라이브러리 미사용)"""

    @staticmethod
    def compute(pattern, filt):
        """패턴과 필터의 위치별 곱셈 합 (점수) 반환"""
        score = 0.0
        n = pattern.size
        for r in range(n):
            for c in range(n):
                score += pattern.get(r, c) * filt.get(r, c)
        return score

    @staticmethod
    def measure_time(pattern, filt, repeat=10):
        """MAC 연산을 repeat회 반복, 평균 시간(ms) 반환"""
        total = 0.0
        for _ in range(repeat):
            start = time.perf_counter()
            MAC.compute(pattern, filt)
            total += time.perf_counter() - start
        return (total / repeat) * 1000.0
