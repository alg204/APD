"""Visualizaciones reproducibles de APD. Consultas de solo lectura."""
import os
import getpass
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import geopandas as gpd
import psycopg2

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'figuras'/'apartado6'
DATA=ROOT/'resultados'/'apartado6'
MV='dw.mv_indicadores_municipio_anio'
YEARS='anio BETWEEN 2020 AND 2025'

def main():
    OUT.mkdir(parents=True,exist_ok=True); DATA.mkdir(parents=True,exist_ok=True)
    conn=psycopg2.connect(host=os.getenv('PG_HOST','localhost'),port=os.getenv('PG_PORT','5432'),dbname=os.getenv('PG_DB','apd_recarga'),user=os.getenv('PG_USER') or input('Usuario PostgreSQL: '),password=os.getenv('PG_PASS') or getpass.getpass('Contrasena PostgreSQL: '))
    conn.set_session(readonly=True,autocommit=True)
    def query(sql,name):
        with conn.cursor() as c:
            c.execute(sql); df=pd.DataFrame(c.fetchall(),columns=[x.name for x in c.description])
        for col in df:
            if any(type(x).__name__=='Decimal' for x in df[col].dropna().head(10)):
                df[col]=pd.to_numeric(df[col],errors='coerce')
        df.to_csv(DATA/(name+'.csv'),index=False); return df
    def save(fig,ax,name,title,ylabel='',xlabel='',note='Fuente: almacén APD. Elaboración propia.'):
        ax.set_title(title,loc='left',fontweight='bold',pad=12); ax.set_ylabel(ylabel); ax.set_xlabel(xlabel)
        fig.text(.02,.015,note,fontsize=8,wrap=True); fig.tight_layout(rect=(0,.06,1,1))
        for ext in ('png','svg'): fig.savefig(OUT/(name+'.'+ext),dpi=180,bbox_inches='tight')
        plt.close(fig); print(name,'OK')
    def bars(df,x,y,name,title,xlabel,note='Fuente: almacén APD. Elaboración propia.'):
        if df.empty: print(name,'sin datos'); return
        fig,ax=plt.subplots(figsize=(10,6)); ax.barh(df[x].astype(str),df[y]); ax.invert_yaxis(); save(fig,ax,name,title,xlabel=xlabel,note=note)
    historical='OCM: red pública operativa registrada, acumulada por fecha disponible; sin bajas históricas. Ceros no prueban ausencia real.'
    try:
        p=query(f'SELECT * FROM dw.v_indicadores_provincia WHERE {YEARS} ORDER BY anio','provincia')
        m=query(f'SELECT * FROM {MV} WHERE {YEARS} ORDER BY anio, municipio','municipios')
        if p.empty or m.empty: raise RuntimeError('No hay indicadores 2020-2025')
        year=int(m.anio.max()); last=m[m.anio==year].copy(); a=m.groupby('anio')[['bev_estimado','phev_estimado']].sum(min_count=1)
        fig,ax=plt.subplots(figsize=(9,5)); a.plot(ax=ax,marker='o'); save(fig,ax,'V01_parque','Evolución del parque eléctrico estimado','Vehículos','Año','Fuente: DGT / almacén APD. BEV y PHEV estimados; municipios con datos.')
        fig,ax=plt.subplots(figsize=(9,5)); ax.plot(p.anio,p.n_puntos_publicos,marker='o'); save(fig,ax,'V02_red','Evolución de tomas públicas registradas','Tomas','Año',historical)
        valid=p[(p.n_puntos_publicos>0)&(p.n_enchufables>0)].copy()
        if len(valid)>=2:
            base=valid.iloc[0]; fig,ax=plt.subplots(figsize=(9,5)); ax.plot(valid.anio,100*valid.n_puntos_publicos/base.n_puntos_publicos,marker='o',label='Tomas registradas'); ax.plot(valid.anio,100*valid.n_enchufables/base.n_enchufables,marker='o',label='Vehículos enchufables'); ax.legend(); save(fig,ax,'V03_crecimiento','Crecimiento comparado',f'Índice {int(base.anio)} = 100','Año',historical+' Solo años con ambas series positivas.')
        else: print('V03 omitida: cobertura temporal insuficiente')
        bars(last.nlargest(15,'n_puntos_publicos'),'municipio','n_puntos_publicos','V04_ranking',f'Tomas públicas registradas · {year}','Tomas',historical)
        bars(last[(last.n_puntos_publicos>0)&last.ve_por_punto.notna()].nlargest(15,'ve_por_punto'),'municipio','ve_por_punto','V05_deficit',f'Vehículos por toma pública · {year}','Vehículos/toma',historical+' Municipios sin tomas se muestran aparte.')
        geo_sql="SELECT municipio_id,nombre,geom FROM dw.dim_municipio WHERE NOT es_sin_especificar AND geom IS NOT NULL"
        points_sql="SELECT f.geom FROM dw.fact_punto_recarga f JOIN dw.dim_acceso a USING(acceso_id) WHERE a.es_publico AND f.es_operativo AND f.geom IS NOT NULL"
        with conn.cursor() as c:
            def geo(sql):
                c.execute('SELECT ST_AsEWKB(q.geom) AS geom FROM ('+sql+') q'); rows=c.fetchall(); return gpd.GeoSeries.from_wkb([bytes(r[0]) for r in rows])
            c.execute('SELECT ST_SRID(geom) FROM dw.dim_municipio WHERE geom IS NOT NULL LIMIT 1'); srid=c.fetchone()[0]
            c.execute('SELECT ST_SRID(geom) FROM dw.fact_punto_recarga WHERE geom IS NOT NULL LIMIT 1'); row=c.fetchone()
            if row:
                boundaries=geo(geo_sql).set_crs(epsg=srid); pts=geo(points_sql).set_crs(epsg=row[0]).to_crs(boundaries.crs)
                fig,ax=plt.subplots(figsize=(8,9)); boundaries.plot(ax=ax,facecolor='none',edgecolor='gray',linewidth=.5)
                if len(pts): pts.plot(ax=ax,markersize=3,alpha=.5)
                ax.set_axis_off(); save(fig,ax,'V06_mapa','Localización de registros públicos operativos',note='Fuente: almacén APD. Los registros pueden compartir ubicación; no equivalen a estaciones distintas.')
        for ident,dim,key,label,title in [('V07','dim_rango_potencia','rango_id','etiqueta','Rangos de potencia'),('V08','dim_conector','conector_id','tipo','Tipos de conector'),('V09','dim_operador','operador_id','nombre_normalizado','Operadores')]:
            d=query(f"SELECT COALESCE(d.{label},'Sin especificar') AS categoria, count(*) AS hechos FROM dw.fact_punto_recarga f LEFT JOIN dw.{dim} d USING ({key}) GROUP BY 1 ORDER BY 2 DESC",ident)
            bars(d.head(15),'categoria','hechos',ident,title,'Registros del hecho de recarga','Fuente: almacén APD. Recuento de hechos, no de estaciones. Hasta 15 categorías.')
        fig,ax=plt.subplots(figsize=(9,5)); ax.scatter(last.n_enchufables,last.n_puntos_publicos,alpha=.6); save(fig,ax,'V10_relacion',f'Vehículos y tomas por municipio · {year}','Tomas registradas','Vehículos enchufables',historical)
        fig,ax=plt.subplots(figsize=(9,5)); ax.plot(p.anio,p.ratio_afir,marker='o'); ax.axhline(1,linestyle='--',label='Referencia 1'); ax.legend(); save(fig,ax,'V11_afir','Indicador orientativo de cobertura AFIR','Ratio','Año',historical+' Indicador analítico municipal/provincial, no certificación legal.')
        zero=last[last.sin_recarga==True].sort_values('n_enchufables',ascending=False); zero.to_csv(DATA/'municipios_sin_recarga.csv',index=False)
        bars(zero.head(15),'municipio','n_enchufables','V12_sin_recarga',f'Municipios sin tomas registradas · {year}','Vehículos enchufables',historical)
    finally: conn.close()
    print('Resultados:',OUT,DATA)

if __name__=='__main__': main()
