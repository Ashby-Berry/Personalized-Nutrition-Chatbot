import unittest,json
from unittest.mock import AsyncMock,Mock
from openwebui_adapter import Tools
class AdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.t=Tools(); self.u={'id':'u'}; self.m={'chat_id':'c'}
        self.p={'age':30,'sex':'male','activity':'active','goal':'maintenance','height_cm':180,'weight_kg':80}
    async def test_missing_identity(self):
        self.assertEqual(json.loads(await self.t.recipe_details('a'))['error'],'session_required')
    async def test_isolation(self):
        self.assertIsNot(self.t._session(self.u,self.m),self.t._session({'id':'v'},self.m))
        self.assertIsNot(self.t._session(self.u,self.m),self.t._session(self.u,{'chat_id':'d'}))
    async def test_no_confirmation(self):
        self.assertEqual(json.loads(await self.t.calculate(self.p,self.u,self.m))['error'],'confirmation_required')
    async def test_decline(self):
        self.assertFalse(json.loads(await self.t.calculate(self.p,self.u,self.m,AsyncMock(return_value=False)))['ok'])
    async def test_accept(self):
        r=self.t._session(self.u,self.m); r.app.targets=Mock(return_value={'target_kcal':2000})
        event=AsyncMock(return_value=True)
        self.assertTrue(json.loads(await self.t.calculate(self.p,self.u,self.m,event))['ok']); event.assert_awaited_once(); r.app.targets.assert_called_once()
    async def test_invalid_profile(self):
        e=AsyncMock(return_value=True); self.assertFalse(json.loads(await self.t.calculate({},self.u,self.m,e))['ok']); e.assert_not_called()
    async def test_shared_transport(self):
        self.assertIs(self.t._session(self.u,self.m).app.transport,self.t._session({'id':'v'},self.m).app.transport)
    async def test_untrusted_recipe(self):
        self.assertFalse(json.loads(await self.t.validate_nutrition({'items':[{'recipe':'fake','servings':1}]},self.u,self.m))['ok'])
