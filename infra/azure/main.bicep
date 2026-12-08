targetScope = 'resourceGroup'

@allowed([
  'dev'
  'test'
  'prod'
])
param environment string = 'dev'
param location string = resourceGroup().location
@minLength(3)
@maxLength(24)
param storageName string
param factoryName string
param connectorName string
param privateEndpointSubnetId string
param blobPrivateDnsZoneId string
param dfsPrivateDnsZoneId string
param ownerTag string

var tags = {
  environment: environment
  owner: ownerTag
  project: 'finance-lakehouse'
}
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    isHnsEnabled: true
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
    publicNetworkAccess: 'Disabled'
    networkAcls: {
      bypass: 'None'
      defaultAction: 'Deny'
      ipRules: []
      virtualNetworkRules: []
    }
  }
}
resource blob 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
  properties: {
    deleteRetentionPolicy: {
      enabled: true
      days: 14
    }
    containerDeleteRetentionPolicy: {
      enabled: true
      days: 14
    }
  }
}
resource landing 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blob
  name: 'landing'
  properties: {
    publicAccess: 'None'
  }
}
resource managed 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blob
  name: 'managed'
  properties: {
    publicAccess: 'None'
  }
}
resource connector 'Microsoft.Databricks/accessConnectors@2023-05-01' = {
  name: connectorName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {}
}
resource factory 'Microsoft.DataFactory/factories@2018-06-01' = {
  name: factoryName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publicNetworkAccess: 'Disabled'
  }
}
var readerRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')
var contributorRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
resource landingReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(landing.id, connector.id, readerRole)
  scope: landing
  properties: {
    roleDefinitionId: readerRole
    principalId: connector.identity.principalId
    principalType: 'ServicePrincipal'
  }
}
resource managedWriter 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(managed.id, connector.id, contributorRole)
  scope: managed
  properties: {
    roleDefinitionId: contributorRole
    principalId: connector.identity.principalId
    principalType: 'ServicePrincipal'
  }
}
resource factoryWriter 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(landing.id, factory.id, contributorRole)
  scope: landing
  properties: {
    roleDefinitionId: contributorRole
    principalId: factory.identity.principalId
    principalType: 'ServicePrincipal'
  }
}
var endpoints = [
  { group: 'blob', zone: blobPrivateDnsZoneId }
  { group: 'dfs', zone: dfsPrivateDnsZoneId }
]
resource endpoint 'Microsoft.Network/privateEndpoints@2023-09-01' = [for ep in endpoints: {
  name: '${storageName}-${ep.group}-pe'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: '${storageName}-${ep.group}'
        properties: {
          privateLinkServiceId: storage.id
          groupIds: [
            ep.group
          ]
        }
      }
    ]
  }
}]
resource dnsGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-09-01' = [for (ep, i) in endpoints: {
  name: 'default'
  parent: endpoint[i]
  properties: {
    privateDnsZoneConfigs: [
      {
        name: ep.group
        properties: {
          privateDnsZoneId: ep.zone
        }
      }
    ]
  }
}]
output accessConnectorId string = connector.id
output storageAccountName string = storage.name
output dataFactoryName string = factory.name
