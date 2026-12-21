---
name: rsconf-component-test
description: Instructions for creating test cases for rsconf components
user-invocable: true
allowed-tools:
- Read
---

# /rsconf-comonent-test — RSConf Component Test

Create the test case inside build1_data as new input and output.


## Test data location

`tests/pkcli/build1_data/<N>-<component>.in/` where N is the next
number and component is the next one. Then create an out with expected
output files that are related to the component. Not all values

## Required db/000.yml keys

Use the minimal file. Figure that out based on each component.
