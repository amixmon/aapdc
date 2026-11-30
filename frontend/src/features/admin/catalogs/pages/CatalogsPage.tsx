import { AddRounded } from '@mui/icons-material';
import {
  Alert,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { banklyticsApi } from '../../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../../shared/components/PageHeader';

type CatalogKind = 'METRIC' | 'UNIT' | 'CURRENCY';

export function CatalogsPage() {
  const queryClient = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [kind, setKind] = useState<CatalogKind>('METRIC');
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [category, setCategory] = useState('FINANCIAL');
  const [valueType, setValueType] = useState('MONEY');
  const [unitCode, setUnitCode] = useState('ETB');
  const [symbol, setSymbol] = useState('');
  const [multiplier, setMultiplier] = useState('1');

  const metricsQuery = useQuery({ queryKey: ['metrics'], queryFn: banklyticsApi.catalogs.metrics });
  const unitsQuery = useQuery({ queryKey: ['units'], queryFn: banklyticsApi.catalogs.units });
  const currenciesQuery = useQuery({ queryKey: ['currencies'], queryFn: banklyticsApi.catalogs.currencies });
  const refresh = () => Promise.all([
    queryClient.invalidateQueries({ queryKey: ['metrics'] }),
    queryClient.invalidateQueries({ queryKey: ['units'] }),
    queryClient.invalidateQueries({ queryKey: ['currencies'] }),
  ]);
  const createRecord = useMutation({
    mutationFn: async () => {
      if (kind === 'UNIT') {
        await banklyticsApi.catalogs.createUnit({ code, name_en: name, symbol: symbol || null, category, multiplier_to_base: multiplier });
        return;
      }
      if (kind === 'CURRENCY') {
        await banklyticsApi.catalogs.createCurrency({ code, name_en: name, symbol: symbol || null, decimal_places: 2 });
        return;
      }
      await banklyticsApi.catalogs.createMetric({ code, name_en: name, category, value_type: valueType, default_unit_code: unitCode, default_currency_code: valueType === 'MONEY' ? 'ETB' : null, is_percentage: valueType === 'PERCENTAGE' });
    },
    onSuccess: () => { setDialogOpen(false); setCode(''); setName(''); void refresh(); },
  });
  const toggleMetric = useMutation({
    mutationFn: ({ id, active }: { id: string; active: boolean }) => banklyticsApi.catalogs.updateMetric(id, { is_active: active }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['metrics'] }),
  });
  const error = metricsQuery.error ?? unitsQuery.error ?? currenciesQuery.error ?? createRecord.error ?? toggleMetric.error;

  return <>
    <PageHeader eyebrow="Administration" title="Statistical catalogs" description="Extensible metric, unit and currency definitions used by every yearly value." actions={<Button variant="contained" startIcon={<AddRounded />} onClick={() => setDialogOpen(true)}>Add definition</Button>} />
    {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
    <Grid container spacing={2.5} sx={{ mb: 2.5 }}><Grid size={{ xs: 12, md: 4 }}><Card><CardContent><Typography variant="overline">Metrics</Typography><Typography variant="h2">{metricsQuery.data?.length ?? 0}</Typography></CardContent></Card></Grid><Grid size={{ xs: 12, md: 4 }}><Card><CardContent><Typography variant="overline">Units</Typography><Typography variant="h2">{unitsQuery.data?.length ?? 0}</Typography></CardContent></Card></Grid><Grid size={{ xs: 12, md: 4 }}><Card><CardContent><Typography variant="overline">Currencies</Typography><Typography variant="h2">{currenciesQuery.data?.length ?? 0}</Typography></CardContent></Card></Grid></Grid>
    <Card><CardContent sx={{ p: 0 }}><Table><TableHead><TableRow><TableCell>Metric</TableCell><TableCell>Category</TableCell><TableCell>Value type</TableCell><TableCell>Canonical unit</TableCell><TableCell>Status</TableCell><TableCell align="right">Action</TableCell></TableRow></TableHead><TableBody>{(metricsQuery.data ?? []).map((metric) => <TableRow key={metric.id}><TableCell><Typography sx={{ fontWeight: 700 }}>{metric.name_en}</Typography><Typography variant="caption" color="text.secondary">{metric.code}</Typography></TableCell><TableCell>{metric.category.replaceAll('_',' ')}</TableCell><TableCell>{metric.value_type}</TableCell><TableCell>{metric.default_unit.name_en}</TableCell><TableCell><Chip size="small" color={metric.is_active ? 'success' : 'default'} label={metric.is_active ? 'Active' : 'Inactive'} /></TableCell><TableCell align="right"><Button color="inherit" onClick={() => toggleMetric.mutate({ id: metric.id, active: !metric.is_active })}>{metric.is_active ? 'Deactivate' : 'Activate'}</Button></TableCell></TableRow>)}</TableBody></Table></CardContent></Card>
    <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm"><DialogTitle>Add catalog definition</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><FormControl><InputLabel>Definition type</InputLabel><Select value={kind} label="Definition type" onChange={(e) => { const nextKind = e.target.value as CatalogKind; setKind(nextKind); setCategory(nextKind === "UNIT" ? "MONETARY" : "FINANCIAL"); }}><MenuItem value="METRIC">Metric</MenuItem><MenuItem value="UNIT">Unit</MenuItem><MenuItem value="CURRENCY">Currency</MenuItem></Select></FormControl><TextField label="Stable code" value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} /><TextField label="English name" value={name} onChange={(e) => setName(e.target.value)} />{kind !== 'CURRENCY' ? <FormControl><InputLabel>Category</InputLabel><Select value={category} label="Category" onChange={(e) => setCategory(e.target.value)}>{(kind === 'UNIT' ? ['MONETARY','COUNT','PERCENTAGE','RATIO','AREA','LENGTH','OTHER'] : ['FINANCIAL','PROFITABILITY','BALANCE_SHEET','DEPOSITS','LENDING','ASSET_QUALITY','INCOME','RATES','CUSTOMERS','TAX']).map((item) => <MenuItem key={item} value={item}>{item.replaceAll('_',' ')}</MenuItem>)}</Select></FormControl> : null}{kind === 'METRIC' ? <><FormControl><InputLabel>Value type</InputLabel><Select value={valueType} label="Value type" onChange={(e) => setValueType(e.target.value)}>{['MONEY','NUMBER','PERCENTAGE','RATIO'].map((item) => <MenuItem key={item} value={item}>{item}</MenuItem>)}</Select></FormControl><FormControl><InputLabel>Default unit</InputLabel><Select value={unitCode} label="Default unit" onChange={(e) => setUnitCode(e.target.value)}>{(unitsQuery.data ?? []).map((unit) => <MenuItem key={unit.id} value={unit.code}>{unit.name_en}</MenuItem>)}</Select></FormControl></> : null}{kind !== 'METRIC' ? <TextField label="Symbol" value={symbol} onChange={(e) => setSymbol(e.target.value)} /> : null}{kind === 'UNIT' ? <TextField label="Multiplier to base" value={multiplier} onChange={(e) => setMultiplier(e.target.value)} /> : null}</Stack></DialogContent><DialogActions><Button onClick={() => setDialogOpen(false)}>Cancel</Button><Button variant="contained" disabled={!code || !name || createRecord.isPending} onClick={() => createRecord.mutate()}>Create</Button></DialogActions></Dialog>
  </>;
}
