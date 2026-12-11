const fs = require('fs');
const solc = require('solc');
const {ethers} = require('ethers');
async function main() {
  const name = 'DocumentRegistry.sol';
  const input = {language:'Solidity', sources:{[name]:{content:fs.readFileSync('contracts/'+name,'utf8')}},settings:{evmVersion:'paris',outputSelection:{'*':{'*':['abi','evm.bytecode.object']}}}};
  const output = JSON.parse(solc.compile(JSON.stringify(input)));
  if (output.errors?.some(e => e.severity === 'error')) throw Error(JSON.stringify(output.errors));
  const artifact = output.contracts[name].DocumentRegistry;
  const provider = new ethers.JsonRpcProvider(process.env.RPC_URL || 'http://127.0.0.1:8545');
  const factory = new ethers.ContractFactory(artifact.abi, artifact.evm.bytecode.object, await provider.getSigner());
  const contract = await factory.deploy();
  await contract.waitForDeployment();
  fs.writeFileSync('../backend/registry.json', JSON.stringify({address:await contract.getAddress(),abi:artifact.abi}));
  console.log('Deployed',await contract.getAddress());
}
main().catch(e => {console.error(e.message);process.exit(1);});
