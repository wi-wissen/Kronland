import os
os.environ.setdefault('NUMBA_THREADING_LAYER','workqueue')
for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMBA_NUM_THREADS'): os.environ.setdefault(k,os.environ.get('KIT_PROCS','2') if k[0]=='N' else '1')
