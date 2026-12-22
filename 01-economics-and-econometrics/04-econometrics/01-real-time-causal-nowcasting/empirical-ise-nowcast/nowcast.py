"""Auditoría empírica pseudo-real-time: actividad de Colombia.

Pregunta: ¿TPM, IPC, desempleo agregados aportan capacidad predictiva sobre
un AR directo de ISE? No equivale a un modelo causal ni usa vintages reales.

Datos: snapshot 2026-11-12 compartido en 00-proyectos-insignia/datos,
macro_mensual.csv y manifiesto.json; ISE anual DANE, IPC nacional DANE,
GEIH sep 2026, TPM BanRep serie 59. Fuentes/documentación en README de datos
y en 01-macroeconomics/06-macro-regime-switching/reports/observed_application.md.
Se reutiliza el snapshot sin ampliar su redistribución; licencia/vintages de
origen requieren revisión independiente. Se comprueba SHA-256 exacto.

Estimando: y_t = crecimiento anual de ISE en puntos porcentuales, medido
en la edición final disponible. En cierre del mes t, publicación de ISE y
desempleo supuesta con d=2 meses (sensibilidad d=3), IPC y TPM t-1.
Persistencia y_{t-d}; estacional y_{t-12}; AR directo con y_{t-d}, y_{t-d-1},
y_{t-12}; modelo ampliado añade TPM_{t-1}, IPC_{t-1}, desempleo medio 12m
_{t-d}. En origen t solo se entrena con etiquetas h<=t-d.
Intercepto libre y regresores estandarizados dentro de la muestra:
beta=(Z'Z+lambda I)^(-1) Z'(y-y_bar), lambda=1 prefijado.
MSE = mean((y-yhat)^2); IC percentil bootstrap circular, B=2000, bloques
de 12 meses sobre la diferencia pareada de pérdidas cuadráticas.
No es inferencia causal, ni IC de error de revisión. No se seleccionan
hiperparámetros mirando holdout; ventana 60m y excluir 2020–21 son sensibilidad.

Ejecución con Python 3.10+ y numpy desde raíz, sin red:
python 01-economics-and-econometrics/04-econometrics/01-real-time-causal-nowcasting/empirical-ise-nowcast/nowcast.py

Resultado verificado Python / numpy 2.3.5: 139 orígenes 2015-01 a 2026-07,
9 comprobaciones. RMSE (persistencia, estacional, AR, macro) en pp:
d2 expansivo: (4.5250, 8.5848, 4.4457, 4.6748);
d3 expansivo: (5.0476, 8.5848, 4.8463, 5.0541);
d2 ventana 60: (4.5250, 8.5848, 5.1793, 6.2130).
MSE macro menos AR d2 expansivo +2.0892; IC [-0.2165,6.2349].
La hipótesis de ganancia incremental del macro no queda respaldada.
Excluyendo 2020–21, AR 2.4929 frente a macro 2.8442 pp. Los resultados
no implican que política monetaria o empleo sean irrelevantes causalmente.
Siguiente paso: datos de publicación históricos y series vintage; no
promueve el programa a S3, se limita al companion de evaluación.
"""
import csv, hashlib, io, json, pathlib, sys
import numpy as np

EXPECTED = "3a7199da44aa355a788ce9cdf2c0638bf4deb7c6f683873ddf6cc59d43df3a10"
REL = "00-proyectos-insignia/datos/procesados/macro_mensual.csv"
NAMES = ("persist", "seasonal", "ar", "macro_ridge")
def read(raw):
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Snapshot macro cambió: actualizar el protocolo explícitamente")
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    dates = [r["mes"] for r in rows]
    months = [int(i[:4])*12+int(i[5:]) for i in dates]
    if any(b-a != 1 for a,b in zip(months, months[1:])):
        raise ValueError("meses no consecutivos")
    z = np.array([[float(r[k]) if r[k] else np.nan for k in
        ("ise_crec","tpm","inflacion","desempleo_12m")] for r in rows])
    return dates,z

def x(z,t,delay,macro=True):
    a = [z[t-delay,0],z[t-delay-1,0],z[t-12,0]]
    if macro:
        a += [z[t-1,1],z[t-1,2],z[t-delay,3]]
    return np.array(a)

def ridge(X,y,a):
    mu = X.mean(axis=0); sd = X.std(axis=0)
    sd = np.where(sd == 0,1,sd)
    w = (X-mu)/sd
    b = np.linalg.solve(w.T@w+a*np.eye(w.shape[1]),w.T@(y-y.mean()))
    return lambda v: float(y.mean()+((v-mu)/sd)@b)

def pred(z,t,delay,window=None):
    # Labels of h <= t-delay are assumed released by the origin t.
    train = [h for h in range(12,t-delay+1)
        if np.isfinite(z[h,0]) and np.isfinite(x(z,h,delay)).all()]
    if window: train=train[-window:]
    if len(train)<60 or not np.isfinite(x(z,t,delay)).all(): return None
    X = np.stack([x(z,h,delay) for h in train]); y=z[train,0]
    v=x(z,t,delay)
    return [float(v[0]),float(v[2]),ridge(X[:,:3],y,1.)(v[:3]),ridge(X,y,1.)(v)]

def run(dates,z,delay=2,window=None):
    rows=[]
    for t,month in enumerate(dates):
        if month<"2015-01" or not np.isfinite(z[t,0]): continue
        p=pred(z,t,delay,window)
        if p is not None:rows.append((month,float(z[t,0]),*p))
    return rows

def scores(rows):
    a=np.asarray([r[1:] for r in rows]); errors=a[:,1:]-a[:,[0]]
    return {n:{"rmse":round(float(np.sqrt((errors[:,i]**2).mean())),4),
        "mae":round(float(np.abs(errors[:,i]).mean()),4)} for i,n in enumerate(NAMES)}

def ci_delta(rows,block=12,B=2000):
    a=np.asarray([r[1:] for r in rows])
    d=(a[:,4]-a[:,0])**2-(a[:,3]-a[:,0])**2
    rng=np.random.default_rng(20261221); n=len(d)
    idx=(rng.integers(0,n,size=(B,int(np.ceil(n/block)),1))+np.arange(block))%n
    sample=d[idx.reshape(B,-1)[:,:n]].mean(axis=1)
    return [round(float(v),4) for v in (d.mean(),*np.quantile(sample,[.025,.975]))]

def report(dates,z):
    result={}
    for d,w in ((2,None),(3,None),(2,60)):
        rows=run(dates,z,d,w)
        key=f"d{d}_w{w or 'expanding'}"
        result[key]={"n":len(rows),"first":rows[0][0],"last":rows[-1][0],"all":scores(rows),
            "excluding_2020_21":scores([r for r in rows if not ("2020-01"<=r[0]<="2021-12")]),
            "delta_macro_minus_ar_mse_ci":ci_delta(rows)}
    return result

def checks(dates,z):
    # Future as well as unreleased current targets must not change output.
    n=0
    for d in (2,3):
        for t in (150,200,250):
            p=pred(z,t,d); q=z.copy()
            q[t-d+1:,0]=99999; q[t:,1:]=88888
            np.testing.assert_allclose(p,pred(q,t,d)); n+=1
    # Numerical oracle for a constant target and arbitrary regressors.
    rng=np.random.default_rng(5); X=rng.normal(size=(100,3))
    assert np.isclose(ridge(X,np.ones(100)*7,1.)([1,2,3]),7); n+=1
    # Same target dates across sensitivities, finite values, baseline exact.
    a=run(dates,z,2); b=run(dates,z,3)
    assert [r[0] for r in a]==[r[0] for r in b]
    assert all(np.isfinite(r[1:]).all() for r in a); n+=1
    m=dates.index(a[0][0]); assert a[0][2]==z[m-2,0]; n+=1
    return n

def main(raw):
    dates,z=read(raw)
    print(json.dumps({"passed_checks":checks(dates,z),"numpy":np.__version__,"metrics":report(dates,z)},indent=2))
if __name__=="__main__":
    main(sys.stdin.buffer.read() if "--stdin" in sys.argv else pathlib.Path(REL).read_bytes())
