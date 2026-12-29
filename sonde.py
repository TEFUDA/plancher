import time, yfinance as yf
print(yf.__version__)
L="AAPL SPY GC=F CL=F ZC=F EURUSD=X USDTRY=X USDZAR=X MC.PA SAP.DE VALE3.SA RELIANCE.NS NPN.JO THYAO.IS PTT.BK BBCA.JK 1155.KL 0700.HK 005930.KS 2330.TW WALMEX.MX COMI.CA 2222.SR ^FCHI ALB.PA CROX PLUG".split()
t=time.time(); d=yf.download(L,period="12y",auto_adjust=True,progress=False,group_by="ticker",threads=4)
print(round(time.time()-t),"s",d.shape)
for s in L:
    try: x=d[s].dropna(); print(s,len(x),x.index[0].date() if len(x) else None,x.index[-1].date() if len(x) else None,round(float(x.Close.iloc[-1]),3) if len(x) else None)
    except Exception as e: print(s,"KO",e)
