# Combien de faux gains fabrique le nombre d'essais ? Règles SANS aucune valeur, paris à cote 1,91 et marge 4,5 %
import numpy as np
from math import sqrt,log
for n in(300,1000,5000,20000):
    s=.955/sqrt(n)*100;print(n,'paris :',' ; '.join(f'{nom} -> {-4.5+s*(sqrt(2*log(N))-(log(log(N))+log(4*np.pi))/(2*sqrt(2*log(N)))):+.0f} %' for nom,N in(('1 000 règles',1e3),('1 million',1e6),('1 milliard',1e9),('1 000 milliards',1e12),('1 trillion (10^18)',1e18))))
# la même loi partout : le favori, à la meilleure cote ?
