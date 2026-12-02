# writes src/bg_manifest.js pointing each background to the real image if present, else the placeholder
import os, json
m = {}
for i in range(1, 10):
    real = f'assets/bg/{i:02d}.png'
    m[f'b{i:02d}'] = real if os.path.exists(real) else f'assets/bg/placeholder/{i:02d}.png'
open('src/bg_manifest.js', 'w').write('window.BG=' + json.dumps(m) + ';')
print(m)
