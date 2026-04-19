from simulator import UserInputSimulator, JsonSimulator


def main():
    print("=== Mini NPU Simulator ===")
    print()
    print("[모드 선택]")
    print("1. 사용자 입력 (3x3)")
    print("2. data.json 분석")
    choice = input("선택: ").strip()

    if choice == "1":
        UserInputSimulator().run()
    elif choice == "2":
        JsonSimulator("data.json").run()
    else:
        print("잘못된 선택입니다.")


if __name__ == "__main__":
    main()
