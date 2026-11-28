import torch, traceback
a,b=torch.load('/tmp/tcqj-failed-matmul.pth',weights_only=True)
for mode in ['saved','random','transpose']:
    try:
        if mode=='saved': x,y=a.cuda(),b.cuda()
        elif mode=='random': x,y=torch.randn((8,24),device='cuda'),torch.randn((24,196608),device='cuda')
        else: x,y=a.cuda(),b.T.contiguous().cuda().T
        print('INPUT',mode,x.shape,y.shape,x.stride(),y.stride(),flush=True)
        z=x @ y
        torch.cuda.synchronize()
        print('PASS',mode,z.shape,flush=True)
    except Exception: traceback.print_exc()
