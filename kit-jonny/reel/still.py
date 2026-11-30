import sys, importlib.util
R=sys.argv[1]; ts=[float(x) for x in sys.argv[2:]]
sys.argv=['reel.py',R,'/dev/null']
import os; spec=importlib.util.spec_from_file_location('reel',os.path.join(os.path.dirname(os.path.abspath(__file__)),'reel.py')); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from PIL import Image
ims=[m.quadro(int(t*m.FPS)).convert('RGB').resize((360,640)) for t in ts]
c=Image.new('RGB',(360*len(ims),640));[c.paste(im,(k*360,0)) for k,im in enumerate(ims)];c.save(R+'/still.png')
