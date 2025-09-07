#!/usr/bin/env python3
"""
Guardrails 테스트 실행 스크립트
"""
import subprocess
import sys
import os
import argparse


def run_command(command, description):
    """명령어 실행 및 결과 출력"""
    print(f"\n{'='*60}")
    print(f"🚀 {description}")
    print(f"{'='*60}")
    print(f"실행 명령어: {' '.join(command)}")
    print()
    
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
        print(f"✅ {description} 완료")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} 실패")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(description='Guardrails 테스트 실행 스크립트')
    parser.add_argument('--test-type', choices=['all', 'lambda', 'hallucination', 'integration'], 
                       default='all', help='실행할 테스트 타입')
    parser.add_argument('--verbose', '-v', action='store_true', help='상세 출력')
    parser.add_argument('--async-only', action='store_true', help='비동기 테스트만 실행')
    
    args = parser.parse_args()
    
    # 현재 디렉토리를 프로젝트 루트로 변경
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.join(script_dir, '..', '..')
    os.chdir(project_root)
    
    print(f"📁 작업 디렉토리: {os.getcwd()}")
    
    # 기본 pytest 옵션
    base_cmd = ['python', '-m', 'pytest']
    if args.verbose:
        base_cmd.append('-v')
    
    success_count = 0
    total_count = 0
    
    if args.test_type == 'all' or args.test_type == 'lambda':
        total_count += 1
        cmd = base_cmd + ['tests/guardrails/test_lambda_handler.py']
        if args.async_only:
            cmd.extend(['-k', 'async'])
        
        if run_command(cmd, "Lambda Handler 테스트"):
            success_count += 1
    
    if args.test_type == 'all' or args.test_type == 'hallucination':
        total_count += 1
        cmd = base_cmd + ['tests/guardrails/test_hallucination_policy.py']
        if args.async_only:
            cmd.extend(['-k', 'async'])
        
        if run_command(cmd, "HallucinationPolicy 테스트"):
            success_count += 1
    
    if args.test_type == 'all' or args.test_type == 'integration':
        total_count += 1
        cmd = base_cmd + ['tests/guardrails/test_integration.py']
        if args.async_only:
            cmd.extend(['-k', 'async'])
        
        if run_command(cmd, "통합 테스트"):
            success_count += 1
    
    # 전체 테스트 요약
    print(f"\n{'='*60}")
    print(f"📊 테스트 결과 요약")
    print(f"{'='*60}")
    print(f"성공: {success_count}/{total_count}")
    print(f"실패: {total_count - success_count}/{total_count}")
    
    if success_count == total_count:
        print("🎉 모든 테스트가 성공했습니다!")
        return 0
    else:
        print("❌ 일부 테스트가 실패했습니다.")
        return 1


def run_individual_tests():
    """개별 테스트 파일 직접 실행"""
    print("\n🔧 개별 테스트 파일 직접 실행")
    print("="*60)
    
    test_files = [
        'tests/guardrails/test_lambda_handler.py',
        'tests/guardrails/test_hallucination_policy.py',
        'tests/guardrails/test_integration.py'
    ]
    
    for test_file in test_files:
        print(f"\n▶️ {test_file} 직접 실행")
        try:
            result = subprocess.run(['python', test_file], capture_output=True, text=True)
            print(result.stdout)
            if result.stderr:
                print("STDERR:", result.stderr)
        except Exception as e:
            print(f"오류: {e}")


if __name__ == "__main__":
    # 명령행 인수가 있으면 main() 실행, 없으면 개별 테스트 실행
    if len(sys.argv) > 1:
        sys.exit(main())
    else:
        print("Guardrails 테스트 실행 스크립트")
        print("사용법:")
        print("  python run_tests.py --test-type all")
        print("  python run_tests.py --test-type lambda --verbose")
        print("  python run_tests.py --test-type hallucination --async-only")
        print("  python run_tests.py --test-type integration")
        print()
        
        # 개별 테스트 파일 실행
        run_individual_tests()