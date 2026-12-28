import random
import numpy as np
import torch
from .network import QNetwork
from .replay_buffer import ReplayBuffer

class DQNAgent:
    def __init__(self, state_dim=6, action_dim=5, lr=3e-4, gamma=.95,
                 epsilon=.9, epsilon_min=.05, epsilon_decay=.995, device=None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.policy = QNetwork(state_dim, action_dim).to(self.device)
        self.target = QNetwork(state_dim, action_dim).to(self.device)
        self.target.load_state_dict(self.policy.state_dict())
        self.optim = torch.optim.Adam(self.policy.parameters(), lr=lr)
        self.buffer = ReplayBuffer()
        self.gamma, self.epsilon = gamma, epsilon
        self.epsilon_min, self.epsilon_decay = epsilon_min, epsilon_decay
        self.steps = 0

    def act(self, state, explore=False):
        if explore and random.random() < self.epsilon:
            return random.randrange(5)
        with torch.no_grad():
            x = torch.tensor(np.asarray(state,dtype=np.float32),device=self.device).unsqueeze(0)
            return int(self.policy(x).argmax(dim=1).item())

    def remember(self, state, action, reward, next_state, done):
        self.buffer.add((state,action,reward,next_state,done))

    def learn(self, batch_size=32):
        if len(self.buffer) < batch_size: return None
        batch = self.buffer.sample(batch_size)
        s,a,r,ns,d = zip(*batch)
        s = torch.tensor(np.asarray(s),dtype=torch.float32,device=self.device)
        ns = torch.tensor(np.asarray(ns),dtype=torch.float32,device=self.device)
        a = torch.tensor(a,dtype=torch.long,device=self.device).unsqueeze(1)
        r = torch.tensor(r,dtype=torch.float32,device=self.device)
        d = torch.tensor(d,dtype=torch.float32,device=self.device)
        q = self.policy(s).gather(1,a).squeeze(1)
        with torch.no_grad():
            target = r + self.gamma*(1-d)*self.target(ns).max(1).values
        loss = torch.nn.functional.smooth_l1_loss(q,target)
        self.optim.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy.parameters(),1.0)
        self.optim.step()
        self.steps += 1
        if self.steps % 100 == 0:
            self.target.load_state_dict(self.policy.state_dict())
        self.epsilon = max(self.epsilon_min,self.epsilon*self.epsilon_decay)
        return float(loss.item())

    def save(self,path):
        torch.save(self.policy.state_dict(),path)

    def load(self,path):
        self.policy.load_state_dict(torch.load(path,map_location=self.device,weights_only=True))
        self.target.load_state_dict(self.policy.state_dict())
