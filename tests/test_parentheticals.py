"""Later courts' descriptions: what is kept, and how the decisions that give them are named."""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_parentheticals as B


class Descriptions(unittest.TestCase):
    def test_tidy(self):
        self.assertEqual(B.tidy('holding that "officers" may search the car without any warrant (emphasis added)'),
                         'Holding that “officers” may search the car without any warrant.')
        self.assertEqual(B.tidy('the court there held that officers may search the car without any warrant'), '')
        self.assertEqual(B.tidy('holding that officers may search the car, quoting Carroll v. United States and others'), '')

    def test_supported(self):
        said = 'Officers with probable cause may search an automobile without a warrant because it is readily mobile.'
        text = ' ' + B.norm(said) + ' '
        stems = {B.stem(w) for w in text.split()}
        self.assertTrue(B.supported('Holding that officers with probable cause may search automobiles without warrants.', text, stems))
        self.assertFalse(B.supported('Holding that officers “with reasonable suspicion” may search an automobile without a warrant.', text, stems))
        self.assertFalse(B.supported('Holding that public schools may regulate lewd student speech at assemblies.', text, stems))

    def test_names(self):
        name = lambda n, c='X', cite='': B.neat([c, 2000, n, cite, '1'])  # noqa: E731
        self.assertEqual(name('DAMAN v. ROCHESTER AREA SCHOOL DISTRICT')[2], 'Daman v. Rochester Area School District')
        self.assertEqual(name("O'BRIEN v. MCDONALD, INC.")[2], "O'Brien v. McDonald, Inc.")
        self.assertEqual(name('SEC v. IBM and AFSCME')[2], 'SEC v. IBM and AFSCME')
        self.assertEqual(name('Smith v. Dist. of Columbia', 'D.C. Cir.', '306 F. Supp. 3d 223')[0], 'D.D.C.')


if __name__ == '__main__':
    unittest.main()
