#!/usr/bin/env python3
"""VCF serialization regressions on artificial records, not an accuracy test."""
import importlib.util
import io
import itertools
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest

import pysam
from sniffles.vcf import VCF, format_genotype

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('vcf_compat', ROOT/'vcf-compat.py')
compat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compat)
PATCH_BUILD = '--patch-build' in sys.argv
if PATCH_BUILD:
    sys.argv.remove('--patch-build')

class Serialization(unittest.TestCase):
    def writer(self, phased, sample='CURRENT'):
        config = NS(qc_nm_measure=False, dev_emit_sv_lengths=False,
                    genotype_none=('.', '.', 0, 0, 0, (None, None)),
                    genotype_format='GT:GQ:DR:DV', phase=phased, mode='genotype_vcf',
                    start_date='20260911', command='synthetic-test', version='Sniffles2',
                    build='2.8.1', sample_ids_vcf=[(0, sample)])
        return VCF(config, io.StringIO())

    def test_header_and_record_matrix(self):
        count = 0
        for phased, old_samples, existing_ps, newline, match in itertools.product(
                [False, True], [[], ['OLD'], ['OLD', 'OTHER']], [False, True],
                ['', '\n', '\r\n'], ['none', 'empty', 'matched']):
            with self.subTest(phased=phased, samples=old_samples, ps=existing_ps, newline=newline, match=match):
                writer = self.writer(phased)
                header = ['##fileformat=VCFv4.2', '##contig=<ID=synthetic,length=30000>',
                          '##INFO=<ID=SVTYPE,Number=1,Type=String,Description="Type">',
                          '##INFO=<ID=END,Number=1,Type=Integer,Description="End">',
                          '##INFO=<ID=SVLEN,Number=1,Type=Integer,Description="Length">']
                if existing_ps:
                    header.append('##FORMAT=<ID=PS,Number=1,Type=Integer,Description="Existing phase set">')
                header.append('#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO' +
                              ('\tFORMAT\t'+'\t'.join(old_samples) if old_samples else ''))
                writer.rewrite_header_genotype('\n'.join(header)+newline)
                original = 'synthetic\t5001\tSYNTHETIC_DEL\tN\t<DEL>\t60\tPASS\tSVTYPE=DEL;END=5081;SVLEN=-80'
                own = (0, 1, 60, 12, 12, ('1', 42))
                matched = (1, 1, 55, 0, 24, ('2', 43))
                call = NS(raw_vcf_line=original+'\tGT\t0/0', genotypes={0: own},
                          genotype_match_sv=None if match == 'none' else NS(genotypes={} if match == 'empty' else {0: matched}))
                writer.rewrite_genotype(call)
                content = writer.handle.getvalue()
                lines = content.splitlines()
                column_line = next(x for x in lines if x.startswith('#CHROM'))
                self.assertEqual(column_line.split('\t')[8:], ['FORMAT', 'CURRENT'])
                ps_headers = [x for x in lines if x.startswith('##FORMAT=<ID=PS,')]
                self.assertEqual(len(ps_headers), int(existing_ps or phased))
                record = lines[-1].split('\t')
                self.assertEqual('\t'.join(record[:8]), original)
                self.assertEqual(record[8], 'GT:GQ:DR:DV'+(':PS' if phased else ''))
                self.assertEqual(record[9], format_genotype(matched if match == 'matched' else own, phased))
                self.assertEqual(len(record[8].split(':')), len(record[9].split(':')))
                with tempfile.TemporaryDirectory(prefix='sniffles-vcf-regression-') as directory:
                    path = Path(directory)/'record.vcf'
                    path.write_text(content)
                    with pysam.VariantFile(str(path)) as parsed:
                        self.assertEqual(list(parsed.header.samples), ['CURRENT'])
                        records = list(parsed)
                        self.assertEqual(len(records), 1)
                        self.assertEqual(records[0].pos, 5001)
                        self.assertEqual(records[0].info['SVLEN'], -80)
                        if phased:
                            self.assertEqual(records[0].samples['CURRENT']['PS'], 43 if match == 'matched' else 42)
                count += 1
        print(f'PASS {count} VCF serialization/header combinations', flush=True)

    def test_missing_column_header_fails(self):
        for header in ['', '##fileformat=VCFv4.2\n', '#CHROM\tPOS\n']:
            with self.subTest(header=header), self.assertRaises(ValueError):
                self.writer(True).rewrite_header_genotype(header)

    def test_null_genotype(self):
        writer = self.writer(True, 'SAMPLE')
        writer.rewrite_genotype(NS(raw_vcf_line='synthetic\t1\tNULL\tN\t<DEL>\t.\t.\t.',
                                   genotypes={0: writer.default_genotype}, genotype_match_sv=None))
        self.assertEqual(writer.handle.getvalue().split('\t')[-1].strip(), './.:0:0:0:.')

@unittest.skipUnless(PATCH_BUILD, 'patch command is build-only; runtime code/record verified separately')
class PatchApplication(unittest.TestCase):
    def test_fail_closed_and_single_application(self):
        with tempfile.TemporaryDirectory(prefix='sniffles-patch-check-') as directory:
            root = Path(directory)
            site, prefix, assets = root/'site', root/'prefix', root/'assets'
            (site/'sniffles').mkdir(parents=True)
            (prefix/'bin').mkdir(parents=True)
            assets.mkdir()
            shutil.copy2(ROOT/'vcf-compat.patch', assets/'vcf-compat.patch')
            paths = [site/'sniffles/vcf.py', prefix/'bin/sniffles']
            for name, path in zip(['vcf.py', 'sniffles'], paths):
                shutil.copy2(ROOT/'doc/sniffles/unpatched'/name, path)
            original = [p.read_bytes() for p in paths]
            paths[0].write_bytes(original[0]+b'\n# unexpected source\n')
            with self.assertRaisesRegex(RuntimeError, 'preimage'):
                compat.apply(assets, prefix, site)
            self.assertEqual(paths[1].read_bytes(), original[1])
            paths[0].write_bytes(original[0])
            patch = (assets/'vcf-compat.patch').read_bytes()
            (assets/'vcf-compat.patch').write_bytes(patch+b'\n')
            with self.assertRaisesRegex(RuntimeError, 'identity'):
                compat.apply(assets, prefix, site)
            self.assertEqual([p.read_bytes() for p in paths], original)
            (assets/'vcf-compat.patch').write_bytes(patch)
            record = compat.apply(assets, prefix, site)
            compat.verify_record(assets, record, {n: p[0] for n, p in compat.HASHES.items()})
            with self.assertRaisesRegex(RuntimeError, 'preimage'):
                compat.apply(assets, prefix, site)
            record['id'] = 'unrecorded-patch'
            with self.assertRaisesRegex(RuntimeError, 'provenance'):
                compat.verify_record(assets, record, {n: p[0] for n, p in compat.HASHES.items()})

if __name__ == '__main__':
    unittest.main(verbosity=2)
