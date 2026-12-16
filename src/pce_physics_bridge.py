"""Frozen author network and its original input layout used by Notebook 4."""
import numpy as np

# Preserve the author model's channel-major input order.
CHANNELS = ("ND", "LP725", "LP780", "SP775")


def original_network():
    import torch
    from torch import nn
    class OriginalNetwork(nn.Module):
        def __init__(self):
            super().__init__()
            sizes=[7916,200,500,1000,500,200,1]
            for i,(a,b) in enumerate(zip(sizes[:-1],sizes[1:]),1):setattr(self,f'fc{i}',nn.Linear(a,b))
            self.relu=nn.ReLU()
        def forward(self,x):
            for i in range(1,6):x=self.relu(getattr(self,f'fc{i}')(x))
            return self.fc6(x)
    model=OriginalNetwork()
    state=torch.load('reference_evidence/original_dl/models/regression_model/model_weights.pth',map_location='cpu',weights_only=True)
    model.load_state_dict(state,strict=True);model.eval()
    return model



def original_inputs(data):
    """Reproduce author zero padding ONLY for neural-network input."""
    X=np.zeros((len(data),4,1979),dtype=np.float32)
    B=np.zeros_like(X)
    lengths=[]
    for i,(_,r) in enumerate(data.iterrows()):
        n=len(r.SP775);lengths.append(n)
        for j,ch in enumerate(CHANNELS):
            y=np.asarray(r[ch],np.float32)
            X[i,j,:n]=y/65536.
            B[i,j,:n]=np.median(y[:10])/65536.
    return X.reshape(len(data),-1),B.reshape(len(data),-1),np.asarray(lengths)

