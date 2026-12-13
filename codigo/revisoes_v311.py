"""Reanalises focais v3.11; executado no namespace do pipeline.py.
Regras fixadas no PROTOCOLO_REVISAO.md antes de inspecionar os resultados.
"""
from itertools import product
import platform
import importlib.metadata

# Contraste pareado: mesmas interrupcoes em A, mesmos criterios da Tabela 4.
oa = O[(O.reg == 'A') & (O.uc >= 500)].sort_values('ini').copy()
ha = distinct_subs_hit('C1', oa.ini.values)
hb = distinct_subs_hit('C2', oa.ini.values)
paired = pd.DataFrame({'inicio': oa.ini.values, 'C1': ha, 'C2': hb})
paired['dia'] = pd.to_datetime(paired.inicio).dt.strftime('%Y-%m-%d')
paired.to_csv(os.path.join(OUT, 'contraste_A_pareado.csv'), index=False, lineterminator='\n')
b = int(((ha == 1) & (hb == 0)).sum())
c = int(((ha == 0) & (hb == 1)).sum())
p_pair = float(binomtest(b, b+c, .5).pvalue) if b+c else 1.
day_delta = paired.assign(delta=ha.astype(int)-hb.astype(int)).groupby('dia').delta.sum()
nonzero = day_delta[day_delta != 0].values
obs_delta = abs(nonzero.sum())
if len(nonzero) <= 20:
    signs = np.array(list(product([-1, 1], repeat=len(nonzero))), dtype=np.int8)
    p_day = float((np.abs(signs @ nonzero) >= obs_delta).mean())
else:
    rng_pd = np.random.default_rng(311)
    signs = rng_pd.choice([-1,1], size=(100000,len(nonzero)))
    p_day = float((1+(np.abs(signs @ nonzero) >= obs_delta).sum())/100001)
R['contraste_A_pareado_v311'] = dict(
    n=int(len(oa)), dias=int(paired.dia.nunique()),
    ambos=int(((ha==1)&(hb==1)).sum()), apenas_C1=b, apenas_C2=c,
    nenhum=int(((ha==0)&(hb==0)).sum()),
    mcnemar_exato_bilateral=p_pair,
    permutacao_sinal_por_dia_p=p_day,
    dias_discordantes=int(len(nonzero)),
    pressuposto='Intercambialidade do sinal C1-C2 por episodio ou por dia; contraste secundario exploratorio.')
R['qp2_energia_contraste_e_episodios'].pop('fisher_A_C1_vs_C2_p', None)
R['qp2_energia_contraste_e_episodios']['mcnemar_A_C1_vs_C2_p'] = p_pair

# Ablacao: so os preditores mudam; alvos individuais, exclusoes, coortes e K fixos.
FE_all = {}
for mm in range(1,7):
    xx=d[d.m==mm]
    ff=pd.DataFrame(index=act[mm])
    ff['drops']=xx.groupby('assinante').size()
    ff['lc']=xx[xx.causa=='Lost-Carrier'].groupby('assinante').size()
    ddx=xx.groupby(['assinante','day']).size()
    ff['days']=ddx.groupby('assinante').size()
    ff['maxday']=ddx.groupby('assinante').max()
    ff['short_ind']=xx[xx.duracao_min<5].groupby('assinante').size()
    ff['ureq']=FE[mm].ureq
    FE_all[mm]=ff.fillna(0)

methods_ab=['persistencia','contagem','logreg','iforest_5vars']
rank_masks={mode:{target:{det:np.zeros((4,ns4),dtype=np.int8) for det in methods_ab}
                 for target in ['dias10','novos']}
            for mode in ['individual','todas']}
point_ab=[];ceil_rows=[];alert_rows=[]
grp_first=S.groupby('assinante').grupo.first()
for pi,mm in enumerate(range(2,6)):
    utr=np.intersect1d(act[mm-1],act[mm]);u=np.intersect1d(act[mm],act[mm+1])
    ft=FE[mm].loc[u];fn=FE[mm+1].loc[u]
    td=set(fn[fn.days>=10].index)
    top_t=set(ft.drops.sort_values(ascending=False,kind='stable').index[:int(np.ceil(.05*len(u)))])
    top_n=set(fn.drops.sort_values(ascending=False,kind='stable').index[:int(np.ceil(.05*len(u)))])
    tn=top_n-top_t
    ftr=FE[mm-1].loc[utr];ftrn=FE[mm].loc[utr]
    ttr0=set(ftr.drops.sort_values(ascending=False,kind='stable').index[:int(np.ceil(.05*len(utr)))])
    ttr1=set(ftrn.drops.sort_values(ascending=False,kind='stable').index[:int(np.ceil(.05*len(utr)))])
    yt_d=(ftrn.days>=10).astype(int).values
    yt_n=np.array([int(s in ttr1 and s not in ttr0) for s in utr])
    mtr=np.array([s not in ttr0 for s in utr])
    for target,tt,nn in [('dias10',td,len(u)),('novos',tn,len(u)-len(top_t))]:
        pp=len(tt);pv=pp/nn;pcmax=min(K_MAIN,pp)/K_MAIN
        ceil_rows.append(dict(t=mm,alvo=target,N=nn,P=pp,K=K_MAIN,prevalencia=pv,
             precisao_max=pcmax,cobertura_max=min(K_MAIN,pp)/pp,lift_max=pcmax/pv))
    for mode,fset in [('individual',FE),('todas',FE_all)]:
        xxtr=np.log1p(fset[mm-1].loc[utr][COLS6].values)
        f=fset[mm].loc[u];xxte=np.log1p(f[COLS6].values)
        scd=StandardScaler().fit(xxtr)
        prd=pd.Series(LogisticRegression(max_iter=1000).fit(scd.transform(xxtr),yt_d).predict_proba(scd.transform(xxte))[:,1],index=u)
        scn=StandardScaler().fit(xxtr[mtr])
        prn=pd.Series(LogisticRegression(max_iter=1000).fit(scn.transform(xxtr[mtr]),yt_n[mtr]).predict_proba(scn.transform(xxte))[:,1],index=u)
        for det in methods_ab:
            if det=='logreg':
                rd=list(prd.sort_values(ascending=False,kind='stable').index)
                rn=list(prn.sort_values(ascending=False,kind='stable').index)
            else:
                rd=detect(f,len(u),det);rn=rd
            ads={'dias10':rd[:K_MAIN],'novos':[s for s in rn if s not in top_t][:K_MAIN]}
            for target,tt,nn in [('dias10',td,len(u)),('novos',tn,len(u)-len(top_t))]:
                aa=ads[target];hh=sum(s in tt for s in aa);pv=len(tt)/nn
                assert len(aa)==K_MAIN
                for s in aa:
                    rank_masks[mode][target][det][pi,sub_j4[s]]=1
                    alert_rows.append(dict(t=mm,modo=mode,alvo=target,detector=det,assinante=s,positivo=int(s in tt)))
                point_ab.append(dict(t=mm,modo=mode,alvo=target,detector=det,N=nn,P=len(tt),K=K_MAIN,
                    hits=hh,prec=hh/K_MAIN,lift=(hh/K_MAIN)/pv,cobertura=hh/len(tt),
                    pct_C2=100*float((grp_first.loc[aa]=='C2').mean())))
abdf=pd.DataFrame(point_ab)
abdf.to_csv(os.path.join(OUT,'ablacao_coletivas_por_mes.csv'),index=False, lineterminator='\n')
pd.DataFrame(alert_rows).to_csv(os.path.join(OUT,'ablacao_coletivas_alertas.csv'),index=False, lineterminator='\n')
pd.DataFrame(ceil_rows).to_csv(os.path.join(OUT,'qp3_tetos_por_mes.csv'),index=False, lineterminator='\n')

# Bootstrap pareado por assinante, condicionado aos rankings ajustados, igual ao principal.
rng_ab=np.random.default_rng(311)
boot_ab={target:{det:{metric:[] for metric in ['prec','lift','cobertura']}
                 for det in methods_ab} for target in ['dias10','novos']}
for rep in range(2000):
    ww=np.bincount(rng_ab.integers(0,ns4,size=ns4),minlength=ns4)
    for target,it,iu in [('dias10',inTd4,inU4),('novos',inTn4,inUn4)]:
        pv=(it*ww).sum(axis=1)/np.maximum(1,(iu*ww).sum(axis=1))
        for det in methods_ab:
            vals={}
            for mode in ['individual','todas']:
                mk=rank_masks[mode][target][det]
                nh=((mk & it)*ww).sum(axis=1);na=(mk*ww).sum(axis=1)
                pp=nh/np.maximum(1,na)
                vals[mode]={'prec':float(pp.mean()),'lift':float((pp/pv).mean()),
                           'cobertura':float((nh/np.maximum(1,(it*ww).sum(axis=1))).mean())}
            for metric in boot_ab[target][det]:
                boot_ab[target][det][metric].append(vals['individual'][metric]-vals['todas'][metric])
absummary=[]
for target in ['dias10','novos']:
 for det in methods_ab:
    x=abdf[(abdf.alvo==target)&(abdf.detector==det)]
    rec={'alvo':target,'detector':det}
    for mode in ['individual','todas']:
        y=x[x.modo==mode]
        rec[mode]={metric:float(y[metric].mean()) for metric in ['prec','lift','cobertura','pct_C2']}
    for metric in ['prec','lift','cobertura']:
        rec['delta_'+metric]=rec['individual'][metric]-rec['todas'][metric]
        rec['delta_'+metric+'_ic95']=[float(q) for q in np.percentile(boot_ab[target][det][metric],[2.5,97.5])]
    absummary.append(rec)
R['qp3_ablacao_coletivas_v311']={'regras':'Alvos exclusivamente individuais e mesmos quatro pares; variar somente atributos. Bootstrap por assinante condicionado aos rankings; B=2000, semente=311.',
    'resumo':absummary,'tetos_por_mes':ceil_rows}

# Sensibilidade exploratoria fixada antes da execucao: >=3 flashes nos 10 min anteriores,
# dentro de 25 km (menor faixa espacial disponivel nos dados sanitizados).
hi_times=np.asarray(c2_sr_300.t.values,dtype='datetime64[ns]')
hi_flashes=np.asarray(L_rad[25],dtype='datetime64[ns]')
hi_count=(np.searchsorted(hi_flashes,hi_times,side='left')-
          np.searchsorted(hi_flashes,hi_times-np.timedelta64(10,'m'),side='left'))
highmask=hi_count>=3
xhi=c2_sr_300.loc[highmask,'med_rec_min'].values
hires={'regra':'>=3 flashes GLM em [-10,0) min, <=25 km; eventos C2 n>=300, sem ANEEL/NAS-Reboot; controle limpo original.',
       'n_exposto':len(xhi),'n_controle':len(x_sg_limpo),'exploratoria':True,
       'margem_sem_calibracao_hardware_s':15}
if len(xhi)>=8 and len(x_sg_limpo)>=8:
    re=np.random.default_rng(311)
    boot_hi=[float(np.median((re.choice(xhi,len(xhi),replace=True)[:,None]-re.choice(x_sg_limpo,len(x_sg_limpo),replace=True)[None,:]).ravel()))*60 for _ in range(10000)]
    hires.update(med_exposto_min=float(np.median(xhi)),med_controle_min=float(np.median(x_sg_limpo)),
        hl_s=float(np.median((xhi[:,None]-x_sg_limpo[None,:]).ravel()))*60,
        hl_ic95_s=[float(q) for q in np.percentile(boot_hi,[2.5,97.5])],
        tost_p={str(margin):float(max(mannwhitneyu(xhi+margin/60,x_sg_limpo,alternative='greater').pvalue,
                                      mannwhitneyu(xhi-margin/60,x_sg_limpo,alternative='less').pvalue)) for margin in [9,12,15]})
else:
    hires['resultado']='Amostra insuficiente pela regra N>=8 por grupo; nao executar TOST.'
R['tost_exposicao_intensa_v311']=hires
R['ambiente_v311']={'python':platform.python_version(),'plataforma':platform.platform(),
    'pacotes':{k:importlib.metadata.version(k) for k in ['numpy','pandas','scipy','scikit-learn','matplotlib']}}
print('v3.11: pareamento, ablacao, tetos e sensibilidade concluidos',flush=True)
