import sys
try:
    nums=list(map(int,sys.stdin.read().split()))
    print("VALID" if len(nums)==2 and all(-1000<=n<=1000 for n in nums) else "INVALID")
except ValueError:
    print("INVALID")
