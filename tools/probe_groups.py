import sys, re, json, concurrent.futures as cf
sys.path.insert(0, '/workspace/dumps-oem/tools')
from fetch import raw

slugs = """oplus oppo oneplus realme xiaomi mi redmi poco blackshark vivo iqoo samsung huawei honor
transsion tecno infinix itel camfone asus meizu google motorola nothing sony fairphone essential
razer lge lenovo nubia zte tcl alcatel hmd nokia sharp kyocera hisense coolpad gionee micromax
lava karbonn bq wiko umidigi oukitel doogee blackview ulefone cubot android mblu meitu smartisan
jio reliance positivo multilaser allcall vsmart""".split()

def check(s):
    try:
        r = raw(f'/dumps/{s}/', method='HEAD')
        return s, r['status']
    except Exception as e:
        return s, f'ERR {e}'

if __name__ == '__main__':
    with cf.ThreadPoolExecutor(5) as ex:
        for s, st in ex.map(check, slugs):
            print(f'{s:14} {st}')
