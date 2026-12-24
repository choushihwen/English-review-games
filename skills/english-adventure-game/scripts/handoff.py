"""Generate a read-only local Git handoff. No network or staging."""
import argparse,subprocess
p=argparse.ArgumentParser()
p.add_argument('repo')
p.add_argument('--base',default='main')
p.add_argument('--next',required=True)
p.add_argument('--tested',default='尚未測試')
p.add_argument('--pending',default='實機驗收及發布狀態待核對')
a=p.parse_args()
def git(*args):
    return subprocess.check_output(['git','-C',a.repo,'-c','core.quotePath=false',*args],text=True).strip()
base=git('rev-parse','--verify','--end-of-options',a.base+'^{commit}')
print('# 英語冒險島交接紀錄')
print('工作分支',git('branch','--show-current') or 'detached HEAD')
print('基準',base,'\n本機提交',git('rev-parse','HEAD'))
print('已提交差異（自共同祖先）\n',git('diff','--name-status',base+'...HEAD') or '無')
print('未提交（含未追蹤）\n',git('status','--porcelain') or '無')
print('測試',a.tested,'\n待確認',a.pending,'\n下一步',a.next)
print('僅依本機狀態，未查詢遠端或執行發布。分享前請檢查檔名及個資。')
