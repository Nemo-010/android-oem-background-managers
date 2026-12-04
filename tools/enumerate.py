import sys, json, re, concurrent.futures as cf
sys.path.insert(0, '/workspace/dumps-oem/tools')
import cg

GROUPS = """oplus oppo oneplus realme xiaomi mi redmi poco blackshark vivo samsung huawei honor
tecno infinix itel camfone asus meizu google motorola sony nothing fairphone essential razer lge
lenovo nubia zte tcl hmd nokia sharp kyocera hisense coolpad gionee micromax lava karbonn bq
wiko umidigi oukitel doogee blackview ulefone cubot android mblu meitu smartisan jio reliance
multilaser allcall vsmart blackberry cat""".split()

def one(g):
    try:
        st, h, _ = cg.page(f'/dumps/{g}/')
        repos = list(dict.fromkeys(re.findall(r"href='/dumps/" + g + r"/([^/']+)/'", h)))
        return g, st, repos, h.rstrip().endswith('</html>')
    except Exception as e:
        return g, 'ERR', [str(e)], False

if __name__ == '__main__':
    out = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for g, st, repos, done in ex.map(one, GROUPS):
            out[g] = {'status': st, 'repos': repos, 'page_complete': done}
            print(f'{g:12} {st} complete={done} n={len(repos)}')
    json.dump(out, open('/workspace/dumps-oem/cache/_groups.json', 'w'), indent=1)
    print('total repos', sum(len(v['repos']) for v in out.values()))
