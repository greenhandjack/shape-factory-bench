import unittest
from contextlib import closing
from pathlib import Path
import tempfile
import sqlite3
import json
import tomllib

from provider_benchmark import cli_catalog, load_profile
from model_benchmark import private_config


class ProviderBenchmarkTests(unittest.TestCase):
    def test_compact_profile_uses_only_the_exact_expanded_model(self):
        compact={"models":[{"model":"deepseek-v4.1-flash","displayName":"DS"}]}
        entry={"slug":"deepseek-v4.1-flash","input_modalities":["text","image"]}
        expanded={"models":[entry,{"slug":"unrelated"}]}
        self.assertEqual(cli_catalog(compact,"deepseek-v4.1-flash",expanded),{"models":[entry]})
        with self.assertRaises(ValueError):
            cli_catalog(compact,"missing-model",expanded)

    def test_profile_lookup_is_read_only_and_preserves_the_selected_provider(self):
        with tempfile.TemporaryDirectory() as temp:
            database=Path(temp)/"profiles.db"
            with closing(sqlite3.connect(database)) as connection:
                connection.execute('CREATE TABLE providers(id TEXT, app_type TEXT, name TEXT, settings_config TEXT, is_current INTEGER)')
                data={"config":'model="ds"\nmodel_provider="gateway"\n',"auth":{"OPENAI_API_KEY":"fixture-not-a-secret"}}
                connection.execute('INSERT INTO providers VALUES(?,?,?,?,?)',('ds','codex','DS',json.dumps(data),0))
                connection.execute('INSERT INTO providers VALUES(?,?,?,?,?)',('current','codex','Current',json.dumps(data),1))
                connection.commit()
            identifier,name,_,config=load_profile('DS',database)
            self.assertEqual((identifier,name,config['model']),('ds','DS','ds'))
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute('SELECT id FROM providers WHERE is_current=1').fetchone()[0],'current')

    def test_isolated_cli_configuration_retains_image_model_catalog(self):
        config={"model_catalog_json":"model-catalog.json"}
        parsed=tomllib.loads(private_config(config,"ds","high","python",Path("trial"),"B01"))
        self.assertEqual(parsed['model_catalog_json'],'model-catalog.json')
        self.assertFalse(parsed['features']['shell_tool'])


if __name__=='__main__':
    unittest.main()
