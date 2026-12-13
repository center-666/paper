"""Insert the paired long-window results with the attack onset as time origin."""
from pathlib import Path
import json,re
p=Path(__file__).resolve().parent
def apply():
    s=(p/'manuscript.md').read_text(encoding='utf8')
    rows=json.loads((p/'experiment_3000_pilot/post_window_results.json').read_text())
    v={(r['Z'],r['n'],r['post_steps']):r for r in rows}
    # Numeric summaries are means of the unfiltered curves.
    assert all(v[z,100,3000]['SIBC'] < v[z,100,2000]['SIBC'] < v[z,100,1000]['SIBC'] for z in (2,4))
    s=re.sub('在每档 100 条配对轨迹的时域比较中，.*?cm²。',f"在每档 100 条配对轨迹上，自攻击起连续评价 1 000、2 000 和 3 000 步，SIBC 在 3 000 步窗口的平均 MSE 最低，两档分别为 {v[2,100,3000]['SIBC']:.5f} 和 {v[4,100,3000]['SIBC']:.5f} cm²。",s,count=1)
    s=re.sub(r"Among 100 matched trajectories.*?respectively\.",f"On 100 paired trajectories per setting, SIBC attained its lowest mean MSE among post-onset windows of 1000, 2000, and 3000 samples at 3000 samples ({v[2,100,3000]['SIBC']:.5f} and {v[4,100,3000]['SIBC']:.5f} cm², respectively).",s,count=1)
    a=s.index('为考察等待期在较长'); b=s.index('### 4.4',a)
    s=s[:a]+("从第 50 步施加偏置起计数，主试验覆盖 1 950 步。延长评价窗口后，等待期占比下降，SIBC 与 PC 的平均 MSE 差距缩小（表 1）。"
       "为比较完整的攻击后 2 000 和 3 000 步，每档从四个固定幅值组各取编号最小的 25 条仿真轨迹，将总长度延至 3 050 步，四种方法共用量测与噪声，PC 沿用主试验门限。"
       "攻击后 2 000 步内，$Z=2$ 时 SIBC、AF、PC 的平均 MSE 分别为 "
       + "、".join(f"{v[2,100,2000][m]:.5f}" for m in ('SIBC','AF','PC'))+" cm²，$Z=4$ 时分别为 "
       +"、".join(f"{v[4,100,2000][m]:.5f}" for m in ('SIBC','AF','PC'))+" cm²。"
       "对这组配对轨迹，攻击后 3 000 步的 SIBC 平均 MSE 在三个长窗口中最低。此时其样本均值在较高触发频率下低于 AF，两档均高于 PC。"
       "各档 100 条配对轨迹给出的 SIBC 与 AF 差值的 95% 分层自助区间在 2 000 步窗口均包含零。"
       "\n\n")+s[b:]
    # Main experiment precision columns extend to the end of its actual archive.
    s=s.replace('| MSE / cm² |','| 512 步 | 1 000 步 | 1 950 步 |',1)
    a=s.index('| $Z$ | 方法');b=s.index('\n\n',a)
    lines=s[a:b].splitlines()
    lines[1]='| '+' | '.join(['---']*10)+' |'
    for i in range(2,len(lines)):
        fields=[c.strip() for c in lines[i].strip('|').split('|')]
        z=(2,4)[(i-2)//4];method=fields[1]
        fields[3:3]=[f"{v[z,8000,n][method]:.5f}" for n in (1000,1950)]
        lines[i]='| '+' | '.join(fields)+' |'
    s=s[:a]+'\n'.join(lines)+s[b:]
    s=s.replace("注　$Z$ 单位为", "注　三列步数均从攻击起点计，数值为相应时段平均 MSE（cm²）。降幅、等待与窗口统计按攻击后 512 步计算。$Z$ 单位为",1)
    s=s.replace('图 3　固定起点下评价窗口内的平均 MSE','图 3　固定起点攻击后 1 950 步的平均 MSE').replace('Fig. 3　Mean MSE within the evaluation window for a fixed attack onset','Fig. 3　Mean MSE over 1950 post-onset samples')
    s=s.replace('细线为逐时刻均值','每档 8 000 条固定起点攻击轨迹。细线为逐时刻均值')
    s=s.replace("图 3 中，SIBC 需等待方向得到确认，早期误差下降慢于 PC。","图 3 中，SIBC 在方向确认前保持标称输出，故早期误差下降慢于 PC。")
    (p/'manuscript.md').write_text(s,encoding='utf8',newline='\n')
if __name__=='__main__':apply()
