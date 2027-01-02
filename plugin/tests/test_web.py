import json

from orion.web import render_page


def test_the_boot_data_cannot_close_the_script():
    page = render_page({"view": "</script><b>"})
    boot = page.split('<script id="orion-boot" type="application/json">')[1].split("</script>")[0]
    assert json.loads(boot) == {"view": "</script><b>"}
